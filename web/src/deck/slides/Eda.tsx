import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { Bars } from '../charts';
import { YearLine } from '../YearLine';

/*
 * Numbers from the hit EDA notebook (Beat-Recommender, stage4_hit_eda_executed): 293,179 tracks
 * of the 298,790 catalog (sleep and white-noise audio left out). Series by year and the artist
 * and word charts are read from the notebook's figures, so they are rounded.
 */

/** Mean per release year, 1980 to 2025 (read from the notebook figure, so rounded). */
const tempo = [
  116.7, 117.4, 116.6, 117.3, 118.8, 118.9, 119.5, 119.6, 119.0, 119.2, 119.9, 117.8, 120.3, 120.1,
  120.2, 119.6, 119.55, 118.4, 119.1, 119.3, 119.5, 118.6, 120.4, 120.9, 121.2, 122.1, 122.0, 123.3,
  122.4, 123.8, 122.3, 122.7, 122.4, 121.8, 122.4, 121.3, 120.6, 121.0, 120.95, 121.0, 120.0, 118.5,
  120.6, 119.4, 121.1, 122.1,
];
const minutes = [
  3.4, 3.53, 3.72, 3.47, 3.73, 3.82, 3.95, 4.05, 4.13, 4.02, 4.15, 3.98, 3.95, 4.16, 4.02, 3.96,
  4.05, 3.99, 4.11, 4.08, 4.14, 4.08, 4.08, 4.1, 4.03, 4.01, 3.97, 4.04, 4.07, 4.0, 3.97, 4.0, 3.94,
  3.92, 3.83, 3.76, 3.78, 3.7, 3.57, 3.49, 3.39, 3.35, 3.27, 3.07, 3.01, 3.01,
];
const explicit = [
  0.5, 0.6, 1.3, 0.6, 1.1, 1.3, 0.9, 1.3, 2.5, 1.3, 2.5, 3.6, 3.7, 5.0, 5.8, 6.2, 7.4, 5.5, 6.6,
  7.2, 10.0, 9.0, 8.5, 9.4, 9.8, 8.9, 7.5, 6.5, 6.4, 8.2, 9.5, 10.2, 9.5, 11.0, 12.3, 15.5, 19.5,
  22.0, 25.6, 25.4, 26.0, 23.7, 24.9, 23.8, 23.9, 25.5,
];

/** Mean tempo, duration and explicit share by release year: three small charts with a y axis. */
export function EdaYearsSlide() {
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Songs got a full minute shorter, and explicit went from 0 to 25%"
      lede="Average by release year, 1980 to 2025. Dotted lines mark where one crawl batch ends and the next begins (2000, 2021), so read the trend, not single steps."
      layout="stack"
    >
      <div className="trio">
        {(
          [
            [
              'Tempo (mean BPM)',
              tempo,
              'var(--chart-1)',
              (v: number) => String(Math.round(v)),
              'Barely moves: 117 to 124 BPM.',
            ],
            [
              'Duration (mean minutes)',
              minutes,
              'var(--chart-3)',
              (v: number) => v.toFixed(1),
              'From about 4.1 minutes down to 3.0.',
            ],
            [
              'Explicit tracks (%)',
              explicit,
              'var(--chart-2)',
              (v: number) => `${String(Math.round(v))}%`,
              'From almost none to one in four.',
            ],
          ] as const
        ).map(([title, data, color, fmt, note], i) => (
          <Reveal key={title} i={3 + i} className="panel chartpanel">
            <h3 className="panel__title">{title}</h3>
            <ChartBox label={`Line chart of ${title} by release year, 1980 to 2025`}>
              {(ratio) => (
                <YearLine
                  values={[...data]}
                  start={1980}
                  ratio={ratio}
                  color={color}
                  format={fmt}
                  marks={[2000, 2021]}
                />
              )}
            </ChartBox>
            <p className="panel__text">{note}</p>
          </Reveal>
        ))}
      </div>
    </SlideFrame>
  );
}

/** Share of all tracks and of hits (%) per genre bucket. */
const genres = [
  { genre: 'latin', all: 17.7, hits: 23.5 },
  { genre: 'hip-hop', all: 11.4, hits: 12.8 },
  { genre: 'pop', all: 9.5, hits: 12.2 },
  { genre: 'rock', all: 8.7, hits: 10.5 },
  { genre: 'country', all: 2.2, hits: 3.2 },
  { genre: 'r&b/soul', all: 2.9, hits: 3.8 },
  { genre: 'other', all: 19.9, hits: 9.8 },
];

export function EdaGenreSlide() {
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Latin is the genre that punches above its weight"
      lede="Genre is the artist's majority Spotify tag, grouped into 19 buckets. Compare each genre's share of all tracks with its share of hits."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Share of all tracks and of hits (%)</h3>
        <ChartBox label="Grouped horizontal bars: latin is 18% of tracks but 23% of hits; other is 20% of tracks and 10% of hits">
          {(ratio) => (
            <Bars
              data={genres}
              x="genre"
              series={[
                { key: 'all', color: 'var(--chart-3)' },
                { key: 'hits', color: 'var(--chart-1)' },
              ]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Violet bars are all tracks, teal bars are hits. Mainstream pop and rock are a minority of
          what the world streams.
        </p>
      </Reveal>
      <div className="stack">
        <Reveal i={4} className="stats stats--col">
          <Stat value="23%" label="of hits are Latin, against 17% of all tracks" />
          <Stat
            value="15.8%"
            label="of country tracks are hits, the highest rate; pop 14.1%, rock 13.4%"
            tone="iris"
          />
          <Stat
            value="≈4%"
            label="for children's, christian and jazz/blues, the lowest"
            tone="lavender"
          />
        </Reveal>
      </div>
    </SlideFrame>
  );
}

const DECADES = [
  [
    '1980s',
    [
      ['S. P. Balasubrahmanyam', 30],
      ['Juan Gabriel', 27],
      ['Sade', 21],
    ],
  ],
  [
    '1990s',
    [
      ['Alka Yagnik', 69],
      ['Luis Miguel', 66],
      ['2Pac', 52],
    ],
  ],
  [
    '2000s',
    [
      ['Kanye West', 33],
      ['Linkin Park', 26],
      ['Eminem', 22],
    ],
  ],
  [
    '2010s',
    [
      ['Drake', 78],
      ['Bad Bunny', 62],
      ['Kendrick Lamar', 55],
    ],
  ],
  [
    '2020s',
    [
      ['Taylor Swift', 149],
      ['Bad Bunny', 115],
      ['Drake', 101],
    ],
  ],
] as const;

const mostHits = [
  { artist: 'Taylor Swift', hits: 200 },
  { artist: 'Drake', hits: 185 },
  { artist: 'Bad Bunny', hits: 175 },
  { artist: 'The Weeknd', hits: 105 },
  { artist: 'Kanye West', hits: 94 },
  { artist: 'Arijit Singh', hits: 93 },
  { artist: 'S. P. Balasubrahmanyam', hits: 93 },
  { artist: 'Kendrick Lamar', hits: 92 },
  { artist: 'Luis Miguel', hits: 86 },
];

export function EdaArtistsSlide() {
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Most hits per decade"
      lede="Counted by today's streams (a 2026 snapshot): a hit is the top 10% of its decade. That is why Latin and South Asian catalogs lead before 2000."
    >
      <div className="decades">
        <h3 className="decades__title">Artists with the most hits in each decade</h3>
        <div className="decades__list">
          {DECADES.map(([decade, names], d) => (
            <Reveal key={decade} i={3 + d} className="decades__row">
              <span className="decades__label mono">{decade}</span>
              <span className="decades__names">
                {names.map(([name, n]) => (
                  <span key={name} className="decades__chip">
                    {name} <b>{n}</b>
                  </span>
                ))}
              </span>
            </Reveal>
          ))}
        </div>
      </div>
      <Reveal i={4} className="chartpanel decades__chart">
        <h3 className="decades__title">Most hits overall, 1980 to 2025</h3>
        <ChartBox label="Horizontal bars: Taylor Swift about 200 hits, Drake 185, Bad Bunny 175, down to Luis Miguel 86">
          {(ratio) => (
            <Bars
              data={mostHits}
              x="artist"
              series={[{ key: 'hits', color: 'var(--chart-1)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
      </Reveal>
    </SlideFrame>
  );
}

const common = [
  { word: 'love', share: 45 },
  { word: 'time', share: 39 },
  { word: 'say', share: 35 },
  { word: 'make', share: 33 },
  { word: 'way', share: 31 },
  { word: 'come', share: 30 },
  { word: 'want', share: 30 },
  { word: 'let', share: 29 },
];

const DISTINCT = ['opps', 'hennessy', 'codeine', 'bentley', 'hunnid', 'bae', 'racks', 'skrrt'];

export function EdaWordsSlide() {
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Hits sing about love, and skrrt"
      lede="Lyrics exist for about 20% of the songs, so this is the English-leaning part of the catalog."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Most common words in hit lyrics (% of hit songs)</h3>
        <ChartBox label="Horizontal bars: love appears in 45% of hit songs, time 39%, say 35%">
          {(ratio) => (
            <Bars
              data={common}
              x="word"
              series={[{ key: 'share', color: 'var(--chart-2)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">The same words lead in every decade, love above all.</p>
      </Reveal>
      <div className="stack">
        <Reveal i={4} className="panel words">
          <h3 className="panel__title">Words that stand out in hits of the same decade</h3>
          <div className="words__cloud">
            {DISTINCT.map((w) => (
              <span key={w} className="words__chip" data-fun={w === 'skrrt'}>
                {w}
              </span>
            ))}
          </div>
          <p className="panel__text">
            Mostly rap and trap vocabulary. Non-hits lean on older words: grief, behold, shall,
            unto.
          </p>
        </Reveal>
        <Reveal i={5} className="stats">
          <Stat value="299" label="words in the median hit" />
          <Stat value="266" label="words in the median non-hit" tone="iris" />
        </Reveal>
      </div>
    </SlideFrame>
  );
}
