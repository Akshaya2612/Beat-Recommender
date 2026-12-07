/**
 * Numbers shown in the presentation. Everything here comes from the project notebooks
 * (01_eda to 05_models_and_proposals in hit-radar, and the Beat-Recommender run 1 notebook),
 * computed on a random 400k-track sample of the 45M-track embeat table unless noted.
 */
export const sample = 398699;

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
