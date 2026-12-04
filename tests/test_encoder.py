import numpy as np
import pytest

import encoder


class FakeEncoder:
    name, sr, dim = "fake", 24000, 8

    def __init__(self):
        self.batches = []

    def encode(self, batch):
        assert all(len(b) == encoder.SLICE_SECONDS * self.sr for b in batch)
        self.batches.append(len(batch))
        return np.stack([[float(b.std())] * self.dim for b in batch]).astype(np.float32)


@pytest.mark.parametrize("name, seconds, n_slices", [
    ("preview30.mp3", 30, 3),     # Deezer preview -> 3 slices
    ("preview29.mp3", 29.6, 3),   # slightly short preview still gives 3
    ("song200.m4a", 200, 3),      # full song -> middle 30 s -> 3
    ("mic12.webm", 12, 1),        # browser mic recording -> 1
    ("short4.wav", 4, 1),         # very short -> padded single slice
])
def test_decode_and_slice(audio, name, seconds, n_slices):
    wav = encoder.decode(audio[name], 24000)
    assert abs(len(wav) / 24000 - seconds) < 0.2
    assert len(encoder.prepare(audio[name], 24000)) == n_slices


def test_window_takes_middle_of_long_audio():
    wav = np.arange(200 * 10, dtype=np.float32)          # 200 s at sr=10
    assert encoder.window(wav, 10)[0] / 10 == 85.0


def test_encode_many_batches_across_clips(audio):
    enc = FakeEncoder()
    prepared = [encoder.prepare(audio[n], enc.sr) for n in ("preview30.mp3", "mic12.webm", "song200.m4a")]
    out = encoder.encode_many(enc, prepared, batch_size=4)
    assert [o.shape for o in out] == [(3, 8), (1, 8), (3, 8)]
    assert enc.batches == [4, 3]


def test_encode_audio_returns_slices_and_mean(audio):
    sl, mean = encoder.encode_audio(FakeEncoder(), audio["mic12.webm"])
    assert sl.shape == (1, 8) and mean.shape == (8,)


def test_degrade_conditions(audio):
    sr = 24000
    wav = encoder.decode(audio["preview30.mp3"], sr)
    for c in encoder.CONDITIONS:
        y = encoder.degrade(wav, sr, c, seed=3)
        assert len(y) == 10 * sr and np.isfinite(y).all()
    clean = encoder.degrade(wav, sr, "clean", seed=3)
    noisy = encoder.degrade(wav, sr, "noise", seed=3)
    snr = 10 * np.log10(np.mean(clean ** 2) / np.mean((noisy - clean) ** 2))
    assert abs(snr - 10) < 0.5
    assert np.array_equal(encoder.degrade(wav, sr, "all", seed=9), encoder.degrade(wav, sr, "all", seed=9))


def test_restore_pos_conv(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("safetensors")
    hub = pytest.importorskip("huggingface_hub")
    from safetensors.torch import save_file
    from torch import nn
    from torch.nn.utils.parametrizations import weight_norm

    def model():
        m = nn.Module(); m.encoder = nn.Module(); m.encoder.pos_conv_embed = nn.Module()
        m.encoder.pos_conv_embed.conv = weight_norm(nn.Conv1d(8, 8, 5, padding=2, groups=2), name="weight", dim=2)
        return m

    g, v = torch.rand(1, 1, 5) + 0.5, torch.randn(8, 4, 5)
    ck = tmp_path / "model.safetensors"
    save_file({"encoder.pos_conv_embed.conv.weight_g": g, "encoder.pos_conv_embed.conv.weight_v": v}, str(ck))

    def fake_download(repo, fname):
        if fname == "model.safetensors":
            return str(ck)
        raise FileNotFoundError(fname)
    monkeypatch.setattr(hub, "hf_hub_download", fake_download)

    class E(encoder.MertEncoder):
        def __init__(self, m):
            self.torch, self.device, self.model = torch, "cpu", m

    e = E(model())
    e._restore_pos_conv()                       # random -> restored
    p = e.model.encoder.pos_conv_embed.conv.parametrizations.weight
    assert torch.equal(p.original0, g) and torch.equal(p.original1, v)
