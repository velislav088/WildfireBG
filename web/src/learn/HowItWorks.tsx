// SPDX-License-Identifier: GPL-3.0-or-later
// How it works (T-067): the model in plain words, with drawings. The ensemble drawing is computed
// here by a tiny toy version of the step rule; the page says so, and none of its numbers are the
// model's (those come from config/spread_model.yaml and are quoted from the report).
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/how.json';
import bg from '../i18n/locales/bg/how.json';
import { colorRamp } from '../map/colorRamp';
import { Link } from '../router';
import { EQUIVALENCE, KRESNA, MODEL, SPEED } from './facts';
import { Cite, useNumber } from './format';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

const rgba = (p: number): string => {
  const [r, g, b, a] = colorRamp(p);
  return `rgba(${r}, ${g}, ${b}, ${a / 255})`;
};

// ---- The landscape: a small hand-drawn fuel map -------------------------------------------
const FUELS = ['none', 'grass', 'shrub', 'forest', 'crop'] as const;
const FUEL_MAP = [
  'ffffssggccccnn',
  'fffffsgggccccn',
  'ffffssggggccnn',
  'fffsssnggggccc',
  'ffssgnnngggccc',
  'fssggnnnsgggcc',
  'ssgggnnsssgggc',
  'sggggnsssssggg',
];
const FUEL_CODE: Record<string, (typeof FUELS)[number]> = {
  n: 'none',
  g: 'grass',
  s: 'shrub',
  f: 'forest',
  c: 'crop',
};

function FuelGrid(): JSX.Element {
  return (
    <svg
      className="learn-drawing is-grid"
      viewBox="0 0 140 80"
      aria-hidden="true"
      focusable="false"
    >
      {FUEL_MAP.flatMap((row, y) =>
        [...row].map((code, x) => (
          <rect
            key={`${x}-${y}`}
            className={`d-fuel d-fuel-${FUEL_CODE[code]}`}
            x={x * 10}
            y={y * 10}
            width="10"
            height="10"
          />
        )),
      )}
    </svg>
  );
}

// ---- One step: a burning cell and its eight neighbours -------------------------------------
function Neighbours(): JSX.Element {
  // Wind toward the east (right): arrows toward the wind are longer, against it shorter. The
  // lengths follow exp(k cos θ) in shape only; k here is a drawing choice, not the model's value.
  const arrows = Array.from({ length: 8 }, (_, index) => {
    const angle = (index * Math.PI) / 4; // 0 = east, counter-clockwise on screen
    const length = 14 * Math.exp(0.45 * Math.cos(angle));
    const [dx, dy] = [Math.cos(angle), -Math.sin(angle)];
    return { index, x2: 90 + dx * (12 + length), y2: 60 + dy * (12 + length), dx, dy };
  });
  return (
    <svg className="learn-drawing" viewBox="0 0 220 120" aria-hidden="true" focusable="false">
      {[0, 1, 2].flatMap((row) =>
        [0, 1, 2].map((col) => (
          <rect
            key={`${row}-${col}`}
            className={row === 1 && col === 1 ? 'd-cell is-burning' : 'd-cell'}
            x={36 + col * 36}
            y={6 + row * 36}
            width="36"
            height="36"
          />
        )),
      )}
      {arrows.map(({ index, x2, y2, dx, dy }) => (
        <line
          key={index}
          className="d-arrow"
          x1={90 + dx * 8}
          y1={60 + dy * 8}
          x2={x2}
          y2={y2}
          markerEnd="url(#how-head)"
        />
      ))}
      <defs>
        <marker
          id="how-head"
          viewBox="0 0 8 8"
          refX="4"
          refY="4"
          markerWidth="5"
          markerHeight="5"
          orient="auto-start-reverse"
        >
          <path className="d-arrow-head" d="M0 0 L8 4 L0 8 z" />
        </marker>
      </defs>
      <g className="d-wind">
        <line x1="170" y1="60" x2="206" y2="60" />
        <path d="M206 54 l10 6 l-10 6 z" />
      </g>
    </svg>
  );
}

// ---- Many fires: a toy ensemble, computed in the browser -----------------------------------
const W = 22;
const H = 13;
const START = { x: 5, y: 6 };
const TOY_MEMBERS = 60;
const TOY_STEPS = 13;

/** A seeded random number generator (mulberry32), so the drawing is the same on every visit. */
function random(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let value = state;
    value = Math.imul(value ^ (value >>> 15), value | 1);
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

/** One toy fire: 0 unburned, n > 0 burning for n more steps, -1 burned out. Returns burned cells. */
function toyFire(seed: number): Uint8Array {
  const next = random(seed);
  let state = new Int8Array(W * H);
  state[START.y * W + START.x] = 2;
  for (let step = 0; step < TOY_STEPS; step += 1) {
    const after = state.slice();
    for (let i = 0; i < state.length; i += 1) {
      if (state[i] <= 0) continue;
      const [x, y] = [i % W, Math.floor(i / W)];
      for (let dy = -1; dy <= 1; dy += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          const [nx, ny] = [x + dx, y + dy];
          if ((!dx && !dy) || nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
          const j = ny * W + nx;
          if (state[j] !== 0 || after[j] !== 0) continue;
          const cos = dx / Math.hypot(dx, dy); // wind toward the east
          if (next() < 0.11 * Math.exp(0.9 * cos)) after[j] = 2;
        }
      }
      after[i] = state[i] === 1 ? -1 : state[i] - 1;
    }
    state = after;
  }
  return Uint8Array.from(state, (value) => (value !== 0 ? 1 : 0));
}

const TOY = (() => {
  const fires = Array.from({ length: TOY_MEMBERS }, (_, member) => toyFire(member + 1));
  const share = new Float64Array(W * H);
  for (const fire of fires) fire.forEach((burned, i) => (share[i] += burned / TOY_MEMBERS));
  return { examples: fires.slice(0, 3), share };
})();

function ToyGrid({ cells, kind }: { cells: ArrayLike<number>; kind: 'member' | 'share' }) {
  return (
    <svg
      className="learn-toy"
      viewBox={`0 0 ${W} ${H}`}
      aria-hidden="true"
      focusable="false"
      shapeRendering="crispEdges"
    >
      <rect className="d-toy-ground" x="0" y="0" width={W} height={H} />
      {Array.from(cells, (value, i) =>
        value > 0 ? (
          <rect
            key={i}
            className={kind === 'member' ? 'd-toy-burned' : undefined}
            style={kind === 'share' ? { fill: rgba(Math.min(1, value)) } : undefined}
            x={i % W}
            y={Math.floor(i / W)}
            width="1"
            height="1"
          />
        ) : null,
      )}
      <circle className="d-toy-start" cx={START.x + 0.5} cy={START.y + 0.5} r="0.45" />
    </svg>
  );
}

// ---- From a click to a map: the parts of the system ----------------------------------------
const FLOW = ['browser', 'api', 'queue', 'workers', 'result'] as const;

export default function HowItWorks(): JSX.Element {
  const { t } = useTranslation();
  const number = useNumber();
  const cpuShare = (SPEED.gpuSeconds / SPEED.cpuSeconds) * 100;

  return (
    <>
      <section className="learn-intro" aria-labelledby="how-title">
        <h1 id="how-title" className="home-title">
          {t('how.title')}
        </h1>
        <p className="home-lede">{t('how.lede')}</p>
      </section>

      <section className="home-section learn-split" aria-labelledby="how-grid">
        <div className="learn-prose">
          <h2 id="how-grid">{t('how.grid.title')}</h2>
          <p>
            {t('how.grid.text', {
              metres: number(MODEL.cellMetres),
              cells: number(MODEL.gridCells),
              classes: number(MODEL.fuelClasses),
            })}
          </p>
          <p>{t('how.grid.assumption')}</p>
        </div>
        <figure className="learn-figure">
          <FuelGrid />
          <figcaption>
            <ul className="learn-key">
              {FUELS.map((fuel) => (
                <li key={fuel}>
                  <span className={`learn-swatch d-fuel-${fuel}`} aria-hidden="true" />
                  {t(`how.grid.fuels.${fuel}`)}
                </li>
              ))}
            </ul>
          </figcaption>
        </figure>
      </section>

      <section className="home-section learn-split" aria-labelledby="how-step">
        <div className="learn-prose">
          <h2 id="how-step">{t('how.step.title')}</h2>
          <p>{t('how.step.text', { neighbours: number(MODEL.neighbours) })}</p>
          <ul className="learn-list">
            {(['fuel', 'moisture', 'wind', 'slope'] as const).map((key) => (
              <li key={key}>
                <strong>{t(`how.step.factors.${key}.name`)}</strong>{' '}
                {t(`how.step.factors.${key}.text`)}
              </li>
            ))}
          </ul>
          <p>{t('how.step.cap', { max: number(MODEL.maxProbability, 2) })}</p>
          <p>
            {t('how.step.example', {
              calm: number(MODEL.grassCalm, 3),
              wind: number(MODEL.grassWind, 2),
              speed: number(MODEL.grassWindSpeed),
            })}
          </p>
        </div>
        <figure className="learn-figure">
          <Neighbours />
          <figcaption>{t('how.step.caption')}</figcaption>
        </figure>
      </section>

      <section className="home-section" aria-labelledby="how-many">
        <div className="learn-prose">
          <h2 id="how-many">{t('how.many.title')}</h2>
          <p>{t('how.many.text', { members: number(MODEL.members) })}</p>
          <p>{t('how.many.monteCarlo')}</p>
        </div>
        <figure className="learn-figure learn-ensemble">
          <div className="learn-toys">
            {TOY.examples.map((cells, index) => (
              <div key={index} className="learn-toy-cell">
                <ToyGrid cells={cells} kind="member" />
                <span>{t('how.many.member', { n: number(index + 1) })}</span>
              </div>
            ))}
            <span className="learn-toy-equals" aria-hidden="true">
              →
            </span>
            <div className="learn-toy-cell is-share">
              <ToyGrid cells={TOY.share} kind="share" />
              <span>{t('how.many.share', { n: number(TOY_MEMBERS) })}</span>
            </div>
          </div>
          <figcaption>{t('how.many.caption', { n: number(TOY_MEMBERS) })}</figcaption>
        </figure>
        <div className="learn-prose">
          <p>{t('how.many.meaning')}</p>
        </div>
      </section>

      <section className="home-section" aria-labelledby="how-repeat">
        <div className="learn-prose">
          <h2 id="how-repeat">{t('how.repeat.title')}</h2>
          <p>{t('how.repeat.text')}</p>
        </div>
      </section>

      <section className="home-section" aria-labelledby="how-gpu">
        <div className="learn-prose">
          <h2 id="how-gpu">{t('how.gpu.title')}</h2>
          <p>{t('how.gpu.text')}</p>
        </div>
        <figure className="learn-figure">
          <ul className="learn-bars">
            <li>
              <span className="learn-bar-name">{t('how.gpu.cpu')}</span>
              <span className="learn-bar-track" aria-hidden="true">
                <span className="learn-bar-fill is-cpu" style={{ width: '100%' }} />
              </span>
              <span className="learn-bar-value">
                {t('how.gpu.seconds', { value: number(SPEED.cpuSeconds, 2) })}
              </span>
            </li>
            <li>
              <span className="learn-bar-name">{t('how.gpu.gpu')}</span>
              <span className="learn-bar-track" aria-hidden="true">
                <span className="learn-bar-fill is-gpu" style={{ width: `${cpuShare}%` }} />
              </span>
              <span className="learn-bar-value">
                {t('how.gpu.seconds', { value: number(SPEED.gpuSeconds, 3) })}
              </span>
            </li>
          </ul>
          <figcaption>
            {t('how.gpu.caption', {
              wind: number(SPEED.figureWind),
              benchmarks: number(SPEED.rows.length),
              members: number(MODEL.members),
              steps: number(SPEED.steps),
              model: KRESNA.modelVersion,
              low: number(SPEED.speedupLow, 1),
              high: number(SPEED.speedupHigh, 1),
            })}
          </figcaption>
        </figure>
        <Cite source="benchmarks" />
      </section>

      <section className="home-section" aria-labelledby="how-cpu">
        <div className="learn-prose">
          <h2 id="how-cpu">{t('how.cpu.title')}</h2>
          <p>
            {t('how.cpu.text', {
              model: KRESNA.modelVersion,
              tolerance: number(EQUIVALENCE.tolerance, 2),
            })}
          </p>
          <p>{t('how.cpu.backup')}</p>
        </div>
      </section>

      <section className="home-section" aria-labelledby="how-flow">
        <div className="learn-prose">
          <h2 id="how-flow">{t('how.flow.title')}</h2>
          <p>{t('how.flow.text')}</p>
        </div>
        <ol className="learn-flow">
          {FLOW.map((part) => (
            <li key={part} className={`learn-flow-part is-${part}`}>
              <h3>{t(`how.flow.${part}.name`)}</h3>
              <p>{t(`how.flow.${part}.text`)}</p>
            </li>
          ))}
        </ol>
        <div className="learn-prose">
          <p>{t('how.flow.waiting')}</p>
          <Link to="/cluster" className="learn-more">
            {t('how.flow.cluster')}
          </Link>
        </div>
        <Cite source="architecture" />
      </section>
    </>
  );
}
