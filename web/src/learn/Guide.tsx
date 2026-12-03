// SPDX-License-Identifier: GPL-3.0-or-later
// The guide (T-067): how to use the map, step by step, with a small drawing of each control.
// The drawings are decorative (aria-hidden): the text says everything they show.
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../i18n';
import en from '../i18n/locales/en/guide.json';
import bg from '../i18n/locales/bg/guide.json';
import { colorRamp, legendGradient } from '../map/colorRamp';
import { Link } from '../router';
import { DEFINITIONS, MODEL } from './facts';
import { useNumber } from './format';

i18n.addResourceBundle('en', 'translation', en, true, true);
i18n.addResourceBundle('bg', 'translation', bg, true, true);

function Drawing({ children }: { children: ReactNode }): JSX.Element {
  return (
    <svg className="learn-drawing" viewBox="0 0 240 150" aria-hidden="true" focusable="false">
      <rect className="d-frame" x="1" y="1" width="238" height="148" rx="14" />
      {children}
    </svg>
  );
}

/** Contour lines of a hill: the same shape as the brand mark, as a quiet terrain. */
function Terrain(): JSX.Element {
  return (
    <g className="d-contour">
      <ellipse cx="120" cy="78" rx="96" ry="56" />
      <ellipse cx="114" cy="80" rx="66" ry="38" />
      <ellipse cx="108" cy="82" rx="36" ry="20" />
    </g>
  );
}

function Ignition({ x, y }: { x: number; y: number }): JSX.Element {
  return <circle className="d-ember" cx={x} cy={y} r="7" />;
}

const rgba = (p: number): string => {
  const [r, g, b, a] = colorRamp(p);
  return `rgba(${r}, ${g}, ${b}, ${a / 255})`;
};

const DRAWINGS: Record<string, () => JSX.Element> = {
  landscape: () => (
    <Drawing>
      <Terrain />
      <rect className="d-outline" x="24" y="18" width="192" height="114" rx="4" />
    </Drawing>
  ),
  ignition: () => (
    <Drawing>
      <Terrain />
      <Ignition x={98} y={74} />
      <path className="d-pointer" d="M104 80 l0 30 l8 -8 l6 13 l6 -3 l-6 -12 l11 0 z" />
    </Drawing>
  ),
  wind: () => (
    <Drawing>
      <circle className="d-dial" cx="120" cy="75" r="56" />
      {Array.from({ length: 8 }, (_, index) => {
        const angle = (index * Math.PI) / 4;
        const [sx, sy] = [Math.sin(angle), -Math.cos(angle)];
        return (
          <line
            key={index}
            className="d-tick"
            x1={120 + sx * 46}
            y1={75 + sy * 46}
            x2={120 + sx * 54}
            y2={75 + sy * 54}
          />
        );
      })}
      {/* The needle points where the wind blows toward: 225°, south-west. */}
      <g transform="rotate(225 120 75)">
        <line className="d-needle" x1="120" y1="75" x2="120" y2="32" />
        <path className="d-needle-head" d="M120 24 l9 14 h-18 z" />
      </g>
      <circle className="d-hub" cx="120" cy="75" r="5" />
    </Drawing>
  ),
  run: () => (
    <Drawing>
      <rect className="d-button" x="40" y="42" width="160" height="40" rx="12" />
      <rect className="d-track" x="40" y="100" width="160" height="6" rx="3" />
      <rect className="d-progress" x="40" y="100" width="96" height="6" rx="3" />
    </Drawing>
  ),
  read: () => (
    <Drawing>
      <Terrain />
      {[0.15, 0.4, 0.65, 0.9].map((p, index) => (
        <ellipse
          key={p}
          cx={88 - index * 6}
          cy={92 - index * 4}
          rx={78 - index * 18}
          ry={44 - index * 10}
          style={{ fill: rgba(p) }}
        />
      ))}
      <Ignition x={66} y={80} />
    </Drawing>
  ),
  time: () => (
    <Drawing>
      <line className="d-axis" x1="28" y1="100" x2="212" y2="100" />
      <path className="d-curve" d="M28 98 C80 96 110 40 212 30" />
      <circle className="d-marker" cx="130" cy="52" r="6" />
      <rect className="d-track" x="28" y="120" width="184" height="6" rx="3" />
      <rect className="d-progress-tint" x="28" y="120" width="102" height="6" rx="3" />
      <circle className="d-thumb" cx="130" cy="123" r="9" />
    </Drawing>
  ),
  history: () => (
    <Drawing>
      {[0, 1, 2].map((row) => (
        <g key={row} transform={`translate(0 ${24 + row * 38})`}>
          <rect
            className={row === 0 ? 'd-row is-chosen' : 'd-row'}
            x="24"
            y="0"
            width="192"
            height="30"
            rx="8"
          />
          <rect
            x="34"
            y="8"
            width="14"
            height="14"
            rx="3"
            style={{ fill: rgba(0.9 - row * 0.3) }}
          />
          <rect className="d-line" x="58" y="10" width={100 - row * 14} height="4" rx="2" />
          <rect className="d-line is-faint" x="58" y="18" width={70} height="4" rx="2" />
        </g>
      ))}
    </Drawing>
  ),
};

const STEPS = ['landscape', 'ignition', 'wind', 'run', 'read', 'time', 'history'] as const;

export default function Guide(): JSX.Element {
  const { t } = useTranslation();
  const number = useNumber();
  const values = {
    windMin: number(MODEL.windMin),
    windMax: number(MODEL.windMax),
    short: number(MODEL.lengths[0]),
    standard: number(MODEL.lengths[1]),
    long: number(MODEL.lengths[2]),
    members: number(MODEL.members),
    seconds: number(MODEL.stepSeconds),
    undo: number(MODEL.undoSeconds),
    history: number(MODEL.historyRuns),
    percent: number(MODEL.examplePercent),
    burned: number(MODEL.exampleBurned),
    of: number(MODEL.exampleOf),
    east: number(DEFINITIONS.east),
    n: number(DEFINITIONS.compass[0]),
    e: number(DEFINITIONS.compass[1]),
    s: number(DEFINITIONS.compass[2]),
    w: number(DEFINITIONS.compass[3]),
    side: number(DEFINITIONS.hectareSide),
  };

  return (
    <>
      <section className="learn-intro" aria-labelledby="guide-title">
        <h1 id="guide-title" className="home-title">
          {t('guide.title')}
        </h1>
        <p className="home-lede">{t('guide.lede')}</p>
      </section>

      <section className="learn-not" aria-labelledby="guide-not">
        <h2 id="guide-not">{t('guide.not.title')}</h2>
        <ul>
          {(['forecast', 'official', 'validated', 'weather'] as const).map((key) => (
            <li key={key}>{t(`guide.not.${key}`)}</li>
          ))}
        </ul>
        <Link to="/method" className="learn-more">
          {t('guide.not.more')}
        </Link>
      </section>

      <section className="home-section" aria-labelledby="guide-steps">
        <h2 id="guide-steps">{t('guide.steps.title')}</h2>
        <ol className="learn-steps">
          {STEPS.map((step) => {
            const Picture = DRAWINGS[step];
            return (
              <li key={step} className="learn-step">
                <div className="learn-step-text">
                  <h3>{t(`guide.steps.${step}.title`)}</h3>
                  <p>{t(`guide.steps.${step}.text`, values)}</p>
                  {i18n.exists(`guide.steps.${step}.more`) && (
                    <p>{t(`guide.steps.${step}.more`, values)}</p>
                  )}
                  {step === 'read' && (
                    <div className="learn-legend">
                      <span className="legend" style={{ background: legendGradient }} />
                      <span className="legend-ticks">
                        {DEFINITIONS.legend.map((tick) => (
                          <span key={tick}>{number(tick)}%</span>
                        ))}
                      </span>
                    </div>
                  )}
                </div>
                <Picture />
              </li>
            );
          })}
        </ol>
      </section>

      <section className="home-section" aria-labelledby="guide-numbers">
        <h2 id="guide-numbers">{t('guide.numbers.title')}</h2>
        <dl className="learn-terms">
          {(['probability', 'wind', 'steps', 'area', 'computed'] as const).map((key) => (
            <div key={key}>
              <dt>{t(`guide.numbers.${key}.term`)}</dt>
              <dd>{t(`guide.numbers.${key}.text`, values)}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="home-section" aria-labelledby="guide-extras">
        <h2 id="guide-extras">{t('guide.extras.title')}</h2>
        <dl className="learn-terms">
          {(['commands', 'undo', 'language'] as const).map((key) => (
            <div key={key}>
              <dt>{t(`guide.extras.${key}.term`)}</dt>
              <dd>{t(`guide.extras.${key}.text`, values)}</dd>
            </div>
          ))}
          <div>
            <dt>{t('guide.extras.cluster.term')}</dt>
            <dd>
              {t('guide.extras.cluster.text')}
              <Link to="/cluster" className="learn-more">
                {t('guide.extras.cluster.link')}
              </Link>
            </dd>
          </div>
        </dl>
      </section>
    </>
  );
}
