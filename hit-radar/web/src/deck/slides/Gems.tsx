import { Bars } from '../charts';
import { ChartBox, Reveal, SlideFrame } from '../SlideKit';
import { earPair, hitNeighbours } from '../stats';

export function GemsSlide() {
  const [played, match] = earPair.songs;
  return (
    <SlideFrame
      kicker="Heard alike? · Is it just our ear?"
      title="Sounding like a hit doesn’t make you one, not even on the same album."
      lede="Blank Space and All You Had To Do Was Stay: same artist, same album (1989), same producers. We heard them as alike before we built anything. The model agrees."
    >
      <Reveal i={3} className="panel pair">
        <h3 className="panel__title">
          Blank Space, and its closest-sounding song out of{' '}
          {earPair.catalog.toLocaleString('en-US')}
        </h3>
        <div className="pair__songs">
          {[played, match].map((s, i) => (
            <div key={s.title} className={`pair__song ${s.hit ? 'pair__song--hit' : ''}`}>
              <span className="pair__label mono">{i === 0 ? 'You play' : 'Its #1 match'}</span>
              <b className="pair__title">{s.title}</b>
              <span className="pair__meta">
                {s.artist} · {s.year} · {s.bpm} BPM
              </span>
              <span className="pair__pop">
                <span className="pair__num">{s.popularity}</span>
                <span className="mono">/100 popularity</span>
              </span>
              <span className="pair__badge mono">{s.hit ? 'hit of the 2010s' : 'not a hit'}</span>
            </div>
          ))}
        </div>
        <p className="pair__link mono">
          similarity {earPair.similarity.toFixed(2)} · same tempo · 9 of Blank Space’s 10
          sound-alikes are less popular
        </p>
        <p className="panel__text">
          Blank Space was released as a single with a video. All You Had To Do Was Stay stayed on
          the album. The difference is outside the audio, and outside our data.
        </p>
      </Reveal>
      <Reveal i={4} className="panel chartpanel">
        <h3 className="panel__title">Hits among 10 songs (other artists only)</h3>
        <ChartBox label="Bars: 10 random catalog songs hold 1.1 hits on average; a hit's 10 closest-sounding songs hold 1.3">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => (v + 1e-9).toFixed(1)}
              data={hitNeighbours}
              x="group"
              series={[{ key: 'hits', color: 'var(--chart-3)' }]}
              ratio={ratio}
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Across the whole catalog, about 9 of a hit’s 10 closest-sounding songs are not hits,
          barely better than picking 10 at random. Blank Space is the normal case, not the
          exception.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
