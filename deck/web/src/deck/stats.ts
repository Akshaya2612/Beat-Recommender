/**
 * Numbers shown in the presentation. Everything here comes from the project notebooks
 * (01_eda to 05_models_and_proposals in hit-radar, and the Beat-Recommender run 1 notebook),
 * computed on a random 400k-track sample of the 45M-track embeat table unless noted.
 */
export const sample = 399814; // 400k random sample after clean() (notebook 01)

/** Share of the sample (%) per release year. */
export const byYear = [
  { year: 1980, share: 0.116 },
  { year: 1981, share: 0.115 },
  { year: 1982, share: 0.11 },
  { year: 1983, share: 0.126 },
  { year: 1984, share: 0.119 },
  { year: 1985, share: 0.125 },
  { year: 1986, share: 0.142 },
  { year: 1987, share: 0.155 },
  { year: 1988, share: 0.169 },
  { year: 1989, share: 0.201 },
  { year: 1990, share: 0.245 },
  { year: 1991, share: 0.246 },
  { year: 1992, share: 0.272 },
  { year: 1993, share: 0.308 },
  { year: 1994, share: 0.369 },
  { year: 1995, share: 0.39 },
  { year: 1996, share: 0.419 },
  { year: 1997, share: 0.465 },
  { year: 1998, share: 0.51 },
  { year: 1999, share: 0.538 },
  { year: 2000, share: 0.683 },
  { year: 2001, share: 0.62 },
  { year: 2002, share: 0.662 },
  { year: 2003, share: 0.734 },
  { year: 2004, share: 0.761 },
  { year: 2005, share: 0.952 },
  { year: 2006, share: 1.07 },
  { year: 2007, share: 1.151 },
  { year: 2008, share: 1.246 },
  { year: 2009, share: 1.385 },
  { year: 2010, share: 1.517 },
  { year: 2011, share: 1.715 },
  { year: 2012, share: 1.853 },
  { year: 2013, share: 2.078 },
  { year: 2014, share: 2.284 },
  { year: 2015, share: 2.552 },
  { year: 2016, share: 2.651 },
  { year: 2017, share: 3.048 },
  { year: 2018, share: 3.671 },
  { year: 2019, share: 4.425 },
  { year: 2020, share: 5.603 },
  { year: 2021, share: 6.322 },
  { year: 2022, share: 7.485 },
  { year: 2023, share: 9.661 },
  { year: 2024, share: 13.206 },
  { year: 2025, share: 15.989 },
];

/** Share of the sample (%) per 10-BPM bin starting at `bpm`. */
export const byTempo = [
  { bpm: '60', share: 2.36 },
  { bpm: '70', share: 5.74 },
  { bpm: '80', share: 9.27 },
  { bpm: '90', share: 11.0 },
  { bpm: '100', share: 10.01 },
  { bpm: '110', share: 9.95 },
  { bpm: '120', share: 14.76 },
  { bpm: '130', share: 11.09 },
  { bpm: '140', share: 8.75 },
  { bpm: '150', share: 4.67 },
  { bpm: '160', share: 4.29 },
  { bpm: '170', share: 4.72 },
  { bpm: '180', share: 2.03 },
  { bpm: '190', share: 1.37 },
];

/** Share of the sample (%) per Spotify popularity bucket (0 to 1 scale). */
export const byPopularity = [
  { bucket: '<.02', share: 39.58 },
  { bucket: '.02-.05', share: 15.37 },
  { bucket: '.05-.1', share: 17.67 },
  { bucket: '.1-.2', share: 15.76 },
  { bucket: '.2-.3', share: 7.07 },
  { bucket: '.3-.4', share: 3.01 },
  { bucket: '.4-.5', share: 1.06 },
  { bucket: '>.5', share: 0.48 },
];

/** Share of the sample (%) per coarse genre family, tracks with no tags left out (51%). */
export const byGenre = [
  { family: 'other', share: 12.4 },
  { family: 'rock/indie', share: 7.7 },
  { family: 'pop', share: 4.2 },
  { family: 'hip hop', share: 4.0 },
  { family: 'electronic', share: 3.4 },
  { family: 'classical', share: 3.1 },
  { family: 'latin', share: 2.9 },
  { family: 'world', share: 2.4 },
];

/** Explained variance (%) of the audio-feature principal components. */
export const pcaAudio = [
  { pc: 'PC1', variance: 32.9, cumulative: 32.9 },
  { pc: 'PC2', variance: 16.4, cumulative: 49.4 },
  { pc: 'PC3', variance: 12.9, cumulative: 62.2 },
  { pc: 'PC4', variance: 10.3, cumulative: 72.5 },
  { pc: 'PC5', variance: 8.8, cumulative: 81.2 },
  { pc: 'PC6', variance: 8.3, cumulative: 89.5 },
  { pc: 'PC7', variance: 4.7, cumulative: 94.3 },
  { pc: 'PC8', variance: 4.1, cumulative: 98.4 },
  { pc: 'PC9', variance: 1.6, cumulative: 100.0 },
];

/** Mean audio feature per subset, to show that the lyrics and MIDI subsets are biased. */
export const subsetBias = [
  { feature: 'Energy', 'All tracks': 0.552, 'Lyrics subset': 0.647, 'MIDI subset': 0.616 },
  { feature: 'Acousticness', 'All tracks': 0.379, 'Lyrics subset': 0.252, 'MIDI subset': 0.293 },
  { feature: 'Instrumentalness', 'All tracks': 0.219, 'Lyrics subset': 0.086, 'MIDI subset': 0.1 },
  { feature: 'Speechiness', 'All tracks': 0.153, 'Lyrics subset': 0.087, 'MIDI subset': 0.051 },
];

/*
 * Audio model and hit analysis. From the Beat-Recommender repo:
 * - notebooks/stage4_search_and_recs.ipynb (run of 2026-12-08, merged 1980-2025 catalog of 273,676 songs),
 *   3,000 test songs from artists the model never saw in training;
 * - notebooks/runs/stage4_hit_eda_executed.ipynb (hit analysis, 5-fold cross-validation grouped by artist).
 * Tempo agreement is scored with Spotify's whole-song tempo (±4%, half/double time counted). The tempo re-rank
 * uses the same Spotify tempo, which notebook 08 (hit-radar) found closer to real MIDI files than the
 * 30-second preview's own estimate (73.6% vs 67.4%), so the re-rank row shows the re-rank doing its job,
 * not an independent check.
 */
export const catalog = {
  selected: 298790,
  withAudio: 273676,
  artists: 54868,
  train: 191585,
  validation: 27797,
  test: 54294,
};

/** Share of the 10 nearest songs (other artists) that share the query's genre / tempo. */
export const retrieval = [
  { method: 'Random', 'Same genre': 0.094, 'Same tempo': 0.232 },
  { method: 'Spotify features', 'Same genre': 0.22, 'Same tempo': 0.794 },
  { method: 'MERT, frozen', 'Same genre': 0.321, 'Same tempo': 0.325 },
  { method: 'Head v1', 'Same genre': 0.367, 'Same tempo': 0.834 },
  { method: 'Head v2', 'Same genre': 0.486, 'Same tempo': 0.32 },
  { method: 'Final + tempo', 'Same genre': 0.475, 'Same tempo': 0.825 },
];

/** A 10-second clip cut at random and degraded: share found as its own song in the top 10 of 273,676. */
export const robustness = {
  phone: { frozen: 0.08, final: 0.757 },
  all: { frozen: 0.014, final: 0.312 },
  noise: { frozen: 0.42, final: 0.873 },
};

/** Hit prediction (hit = top 10% of popularity within its decade), gradient boosting, ROC-AUC. */
export const hitAuc = [
  { model: 'Year + genre', auc: 0.613 },
  { model: 'Spotify audio features', auc: 0.601 },
  { model: 'Features + year + genre', auc: 0.649 },
  { model: 'MERT audio + year + genre', auc: 0.646 },
  { model: 'All of the above', auc: 0.658 },
  { model: 'All + artist popularity', auc: 0.774 },
];

/** Share of songs that are hits, with songs split into five equal groups by their artist's popularity. */
export const hitRateByArtist = [
  { fifth: 'Least known', rate: 2.1 },
  { fifth: '2nd', rate: 6.4 },
  { fifth: '3rd', rate: 10.2 },
  { fifth: '4th', rate: 15.3 },
  { fifth: 'Best known', rate: 22.8 },
];

/**
 * Hit prediction across Embeat (hit-radar notebook 09): 1.5M random songs, hit = top 1% of popularity within
 * its decade (1.06% of songs), 3-fold cross-validation grouped by artist, gradient boosting. "Top 5%" repeats
 * it inside the top 5% of each decade (77,123 songs, hit rate 20.7%), the range our audio catalog lives in.
 */
export const hitPopulation = [
  { features: 'Artist popularity only', 'All songs': 0.912, 'Top 5% only': 0.727 },
  { features: 'Year + genre', 'All songs': 0.758, 'Top 5% only': 0.594 },
  { features: 'Sound (Spotify features)', 'All songs': 0.722, 'Top 5% only': 0.592 },
  { features: 'Sound + year + genre', 'All songs': 0.813, 'Top 5% only': 0.625 },
  { features: 'All + artist popularity', 'All songs': 0.944, 'Top 5% only': 0.748 },
];

/** Tempo within 4% of the real MIDI tempo, half/double time accepted (hit-radar notebook 08, 5,892 songs). */
export const tempoVsMidi = { spotify: 0.736, preview: 0.674 };

/** What the Deezer crawl returned for the 298,790 selected tracks (Beat-Recommender stage 4 notebook, section 2). */
export const crawlOutcome = [
  { result: 'Preview found · 273,676', songs: 273676 },
  { result: 'No preview · 17,675', songs: 17675 },
  { result: 'No ISRC match · 5,250', songs: 5250 },
  { result: 'Rate-limited · 1,691', songs: 1691 },
  { result: 'Failed · 498', songs: 498 },
];

/** MERT embedding job (stage 4 notebook, section 1) and genre classifier on unseen artists (section 8). */
export const mert = {
  vectors: 1092848, // 4 per song: three 10-second slices and their mean, 768 numbers each
  slices: 819172,
  augmentedSongs: 14928, // x 4 simulated conditions (noise, room, phone, all three)
};
export const genreProbe = [
  { features: 'Most common genre', accuracy: 0.227 },
  { features: 'Spotify’s 9 features', accuracy: 0.247 },
  { features: 'MERT, frozen', accuracy: 0.475 },
  { features: 'MERT + our head (v2)', accuracy: 0.572 },
];

/**
 * Model checks for the Methods slide (Beat-Recommender stage 4 notebook, validation and test sets).
 * Validation scores per training epoch: head v1 learns tempo while genre stays flat; head v2 the reverse.
 */
export const trainingCurves = {
  v1: {
    genre: [
      0.356, 0.357, 0.362, 0.366, 0.364, 0.364, 0.364, 0.365, 0.365, 0.364, 0.361, 0.364, 0.363,
      0.366, 0.365,
    ],
    tempo: [
      0.765, 0.806, 0.813, 0.821, 0.826, 0.833, 0.839, 0.841, 0.842, 0.844, 0.847, 0.846, 0.846,
      0.847, 0.847,
    ],
  },
  v2: {
    genre: [
      0.432, 0.446, 0.452, 0.456, 0.462, 0.463, 0.466, 0.467, 0.466, 0.467, 0.468, 0.471, 0.472,
      0.477, 0.475, 0.475, 0.477, 0.477, 0.479, 0.476,
    ],
    tempo: [
      0.31, 0.309, 0.311, 0.312, 0.311, 0.312, 0.311, 0.311, 0.314, 0.31, 0.311, 0.311, 0.317,
      0.313, 0.311, 0.311, 0.31, 0.31, 0.312, 0.313,
    ],
  },
};

/** Share of a test song's 10 nearest songs by the same (never seen) artist. */
export const sameArtist = { spotify: 0.0074, frozen: 0.078, final: 0.183 };

/** Median rank of the real song for a 10-second simulated phone clip, among 273,676 (276 test songs). */
export const phoneMedianRank = { frozen: 4346, final: 1 };

/** Top-10 genre agreement of the final model, by the query's genre (test queries). */
export const genreAgreementBy = { hipHop: 0.648, latin: 0.639, christian: 0.223, childrens: 0.216 };

/**
 * The direct test (Beat-Recommender notebooks/heard_alike.ipynb, run on the demo's model files): for each song,
 * its 10 closest-sounding songs by other artists vs 10 random songs of the same genre and decade. Popularity is
 * a song's position among the catalog's songs of the same year (0 to 1). A hit is the top 10% of its decade.
 * Run of 2026-12-08 on 29,997 random catalog songs (the notebook's last cell prints this block).
 */
export interface HeardAlike {
  pending: boolean;
  songs: number;
  hits: number;
  spearman: { sound: number; shelf: number; random: number };
  spearmanCi: { sound: number[]; shelf: number[] };
  hitNeighboursAreHits: { sound: number; shelf: number; random: number };
  hitNeighboursBottomHalf: number;
  hitsWith3BottomHalf: number;
  curve: { bin: string; sound: number; shelf: number; random: number }[];
  era?: {
    sameDecade: { sound: number; genreAnyDecade: number; random: number };
    popSameDecade: number;
    popSameGenre: number;
    popSongs: number;
  };
  siblings?: {
    songs: number;
    spearmanSound: number;
    spearmanRandom: number;
    hitSiblingsNotHits: number;
  };
}

export const heardAlike: HeardAlike = {
  pending: false,
  songs: 29997,
  hits: 3151,
  spearman: {
    sound: 0.123,
    shelf: 0.064,
    random: -0.003,
  },
  spearmanCi: {
    sound: [0.112, 0.133],
    shelf: [0.053, 0.076],
  },
  hitNeighboursAreHits: {
    sound: 0.141,
    shelf: 0.119,
    random: 0.105,
  },
  hitNeighboursBottomHalf: 0.452,
  hitsWith3BottomHalf: 0.875,
  era: {
    sameDecade: {
      sound: 0.569,
      genreAnyDecade: 0.309,
      random: 0.263,
    },
    popSameDecade: 0.528,
    popSameGenre: 0.265,
    popSongs: 2861,
  },
  siblings: {
    songs: 22496,
    spearmanSound: 0.241,
    spearmanRandom: 0.176,
    hitSiblingsNotHits: 0.712,
  },
  curve: [
    {
      bin: '0-10%',
      sound: 0.49,
      shelf: 0.491,
      random: 0.502,
    },
    {
      bin: '10-20%',
      sound: 0.49,
      shelf: 0.493,
      random: 0.5,
    },
    {
      bin: '20-30%',
      sound: 0.49,
      shelf: 0.494,
      random: 0.501,
    },
    {
      bin: '30-40%',
      sound: 0.498,
      shelf: 0.497,
      random: 0.501,
    },
    {
      bin: '40-50%',
      sound: 0.495,
      shelf: 0.497,
      random: 0.499,
    },
    {
      bin: '50-60%',
      sound: 0.501,
      shelf: 0.494,
      random: 0.499,
    },
    {
      bin: '60-70%',
      sound: 0.506,
      shelf: 0.501,
      random: 0.498,
    },
    {
      bin: '70-80%',
      sound: 0.514,
      shelf: 0.504,
      random: 0.502,
    },
    {
      bin: '80-90%',
      sound: 0.522,
      shelf: 0.507,
      random: 0.5,
    },
    {
      bin: '90-100%',
      sound: 0.538,
      shelf: 0.517,
      random: 0.5,
    },
  ],
};

/**
 * How hits differ from the rest in sound, Cohen's d (positive: hits are higher), our 293,179-song catalog without
 * functional audio, hit = top 10% of its decade (Beat-Recommender notebooks/runs/stage4_hit_eda_executed.ipynb,
 * section 5). By decade where the change is the story.
 */
export const hitSound = [
  { feature: 'Loudness', d: 0.19 },
  { feature: 'Energy', d: 0.12 },
  { feature: 'Danceability', d: 0.09 },
  { feature: 'Tempo', d: 0.05 },
  { feature: 'Acousticness', d: -0.16 },
  { feature: 'Speechiness', d: -0.19 },
  { feature: 'Instrumentalness', d: -0.2 },
];
export const hitSoundArtist = { all: 0.82, by2010s: 1.03 };
export const hitSoundShift = {
  speech1980s: -0.54,
  speech2010s: -0.01,
  energy1990s: 0.18,
  energy2010s: 0.01,
};

/**
 * Hits next to their least-played sound-alike by another artist (heard_alike.ipynb section 9): popularity is the
 * sound-alike's position among our catalog's songs of the same year. Listen before using one on stage.
 */
export const unheardTwins = [
  {
    hit: 'Nonsense · Sabrina Carpenter',
    twin: 'You Know. · Evan and Eris',
    similarity: 0.82,
    pop: 0.03,
  },
  { hit: 'Kill Bill · SZA', twin: 'Magic or Medicine · Hope Tala', similarity: 0.67, pop: 0.07 },
  {
    hit: 'Flowers · Miley Cyrus',
    twin: 'Barely on My Mind · The Regrettes',
    similarity: 0.64,
    pop: 0.07,
  },
];
