"""Shared audio encoder: the ONE place that turns audio into vectors.

Used by the batch job (catalog previews) and the demo app (uploads and mic
recordings), so both go through identical steps:

    bytes (mp3 / wav / webm / m4a) -> mono float audio at the model's rate
    -> a 30 s window (middle of a long song; previews/recordings used as is)
    -> 10 s slices (3 for a 30 s preview, 1 for a ~10 s recording)
    -> one vector per slice, plus their mean

Requires the ffmpeg binary.
"""
import os
import subprocess
import tempfile

import numpy as np

WINDOW_SECONDS = 30
SLICE_SECONDS = 10
MAX_SLICES = 3
MIN_LAST_SLICE = 0.8  # keep a partial last slice only if it is >= 80% full


BPM_SR = 24000   # BPM is always measured at this rate, on the same 30 s window, for clips and catalog


def estimate_bpm(wav: np.ndarray, sr: int = BPM_SR):
    """Tempo in BPM with librosa's beat tracker, or None. The demo (your clip) and the
    catalog job (every preview) both call this, so both sides make the same mistakes
    (e.g. both read a 140 BPM trap song as 70)."""
    try:
        import librosa
        t, _ = librosa.beat.beat_track(y=window(wav, sr), sr=sr)
        t = float(np.atleast_1d(t)[0])
        return t if 40 <= t <= 250 else None
    except Exception:
        return None


# ---------------------------------------------------------------- audio prep
def decode(data: bytes, sr: int) -> np.ndarray:
    """Any audio file's bytes -> mono float32 at `sr`. Uses a temp file
    because some containers (m4a/mp4) can't be read from a pipe."""
    with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as f:
        f.write(data)
        path = f.name
    try:
        out = subprocess.run(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path,
             "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"],
            capture_output=True, check=True,
        ).stdout
    finally:
        os.unlink(path)
    return np.frombuffer(out, dtype=np.float32).copy()


def window(wav: np.ndarray, sr: int, seconds: int = WINDOW_SECONDS) -> np.ndarray:
    """Full songs: take the middle `seconds`. Short audio: use it as is."""
    n = int(seconds * sr)
    if len(wav) <= int(n * 1.15):
        return wav[:n]
    start = (len(wav) - n) // 2
    return wav[start:start + n]


def slices(wav: np.ndarray, sr: int) -> list:
    """Split into fixed 10 s slices (zero-padded), between 1 and MAX_SLICES."""
    L = int(SLICE_SECONDS * sr)
    full, rem = divmod(len(wav), L)
    k = full + (1 if rem >= MIN_LAST_SLICE * L else 0)
    k = max(1, min(MAX_SLICES, k))
    out = []
    for i in range(k):
        s = wav[i * L:(i + 1) * L]
        if len(s) < L:
            s = np.pad(s, (0, L - len(s)))
        out.append(s.astype(np.float32))
    return out


def prepare(data: bytes, sr: int) -> list:
    return slices(window(decode(data, sr), sr), sr)


# ------------------------------------------------- robustness (degraded audio)
CONDITIONS = ["clean", "noise", "room", "phone", "all"]


def _add_noise(x, rng, snr_db):
    p = np.mean(x ** 2) + 1e-12
    n = rng.standard_normal(len(x)).astype(np.float32)
    return x + n * np.sqrt(p / (10 ** (snr_db / 10)) / np.mean(n ** 2))


def _room(x, sr, rng, rt60=0.5):
    from scipy.signal import fftconvolve

    t = np.arange(int(rt60 * sr)) / sr
    ir = rng.standard_normal(len(t)) * np.exp(-6.9 * t / rt60)   # -60 dB at rt60
    ir[0] = 1.0
    y = fftconvolve(x, ir.astype(np.float32))[: len(x)]
    return y * (np.abs(x).max() / (np.abs(y).max() + 1e-9))


def _phone(x, sr):
    from scipy.signal import butter, sosfilt

    sos = butter(4, [300, min(3400, sr / 2 - 1)], btype="band", fs=sr, output="sos")
    y = sosfilt(sos, x)
    y = y / (np.abs(y).max() + 1e-9)
    return np.tanh(2.0 * y) * 0.9                                   # mild speaker clipping


def degrade(wav: np.ndarray, sr: int, condition: str, seed: int = 0) -> np.ndarray:
    """A 10 s query cut from a random offset (not aligned with the stored
    slices), then degraded the way a phone held near a speaker would hear it."""
    rng = np.random.default_rng(seed)
    L = int(SLICE_SECONDS * sr)
    start = int(rng.integers(0, max(1, len(wav) - L)))
    x = wav[start:start + L]
    if len(x) < L:
        x = np.pad(x, (0, L - len(x)))
    x = x.astype(np.float32)
    if condition == "noise":
        x = _add_noise(x, rng, snr_db=10)
    elif condition == "room":
        x = _room(x, sr, rng)
    elif condition == "phone":
        x = _phone(x, sr)
    elif condition == "all":
        x = _add_noise(_phone(_room(x, sr, rng), sr), rng, snr_db=15)
    return x.astype(np.float32)


# ------------------------------------------------------------------- models
class MertEncoder:
    name, sr, dim = "mert", 24000, 768
    repo = "m-a-p/MERT-v1-95M"

    def __init__(self, device="cpu"):
        import torch
        from transformers import AutoModel, Wav2Vec2FeatureExtractor

        self.torch, self.device = torch, device
        self.proc = Wav2Vec2FeatureExtractor.from_pretrained(self.repo, trust_remote_code=True)
        self.model = AutoModel.from_pretrained(self.repo, trust_remote_code=True).to(device).eval()
        self._restore_pos_conv()

    def _restore_pos_conv(self):
        """Newer PyTorch stores weight-normed convs as parametrizations
        (original0/original1) while the MERT checkpoint has weight_g/weight_v,
        which triggers a 'newly initialized' warning. Copy the checkpoint
        values in explicitly and report whether they were actually missing."""
        torch = self.torch
        conv = self.model.encoder.pos_conv_embed.conv
        params = getattr(conv, "parametrizations", None)
        if params is None or not hasattr(params, "weight"):
            return  # old-style weight norm: names match, nothing to fix

        from huggingface_hub import hf_hub_download

        sd = None
        for fname in ("model.safetensors", "pytorch_model.bin"):
            try:
                path = hf_hub_download(self.repo, fname)
            except Exception:  # noqa: BLE001 - file not in this repo
                continue
            if fname.endswith(".safetensors"):
                from safetensors.torch import load_file
                sd = load_file(path)
            else:
                sd = torch.load(path, map_location="cpu")
            break
        g = sd and sd.get("encoder.pos_conv_embed.conv.weight_g")
        v = sd and sd.get("encoder.pos_conv_embed.conv.weight_v")
        if g is None or v is None:
            print("WARNING: could not find MERT pos_conv weights to verify")
            return

        o0, o1 = params.weight.original0, params.weight.original1
        diff = max((o0.detach().float().cpu() - g.float()).abs().max().item(),
                   (o1.detach().float().cpu() - v.float()).abs().max().item())
        with torch.no_grad():
            o0.copy_(g.to(o0.device, o0.dtype))
            o1.copy_(v.to(o1.device, o1.dtype))
        print(f"MERT pos_conv check: max difference before restore = {diff:.3g} "
              f"({'already loaded, warning was harmless' if diff == 0 else 'WAS RANDOM, now fixed'})")

    def encode(self, batch: list) -> np.ndarray:
        """batch of equal-length 10 s arrays -> [B, 768]: mean over time,
        then mean over all 13 hidden layers (a standard MERT summary)."""
        torch = self.torch
        inputs = self.proc(batch, sampling_rate=self.sr, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        with torch.inference_mode():
            hs = self.model(**inputs, output_hidden_states=True).hidden_states
        h = torch.stack(hs)              # [layers, B, T, 768]
        return h.mean(dim=2).mean(dim=0).float().cpu().numpy()


class ClapEncoder:
    name, sr, dim = "clap", 48000, 512
    repo = "laion/clap-htsat-unfused"

    def __init__(self, device="cpu"):
        import torch
        from transformers import ClapModel, ClapProcessor

        self.torch, self.device = torch, device
        self.proc = ClapProcessor.from_pretrained(self.repo)
        self.model = ClapModel.from_pretrained(self.repo).to(device).eval()

    def encode(self, batch: list) -> np.ndarray:
        torch = self.torch
        try:
            inputs = self.proc(audios=batch, sampling_rate=self.sr, return_tensors="pt")
        except TypeError:  # newer transformers renamed the argument
            inputs = self.proc(audio=batch, sampling_rate=self.sr, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        with torch.inference_mode():
            out = self.model.get_audio_features(**inputs)
        return out.float().cpu().numpy()


ENCODERS = {"mert": MertEncoder, "clap": ClapEncoder}


def load(name: str, device: str = "cpu"):
    return ENCODERS[name](device=device)


# ------------------------------------------------------------ main helpers
def encode_many(enc, prepared: list, batch_size: int = 64) -> list:
    """prepared: list of slice-lists (one per clip). Returns, per clip,
    an array [n_slices, dim]. Slices from many clips share GPU batches."""
    flat, owner = [], []
    for i, sl in enumerate(prepared):
        flat.extend(sl)
        owner.extend([i] * len(sl))
    vecs = np.zeros((len(flat), enc.dim), dtype=np.float32)
    for s in range(0, len(flat), batch_size):
        vecs[s:s + batch_size] = enc.encode(flat[s:s + batch_size])
    out = [[] for _ in prepared]
    for v, i in zip(vecs, owner):
        out[i].append(v)
    return [np.stack(v) for v in out]


def encode_audio(enc, data: bytes):
    """For the demo: one upload or mic recording -> (slice_vectors, mean_vector)."""
    sl = encode_many(enc, [prepare(data, enc.sr)])[0]
    return sl, sl.mean(axis=0)
