// SPDX-License-Identifier: GPL-3.0-or-later
// A toast that offers to undo an action that cleared or replaced a result. It waits while the
// pointer or focus is on it, so nobody loses the chance to undo by reading slowly.
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Keys, shortcutKeys, ariaShortcut } from './shortcuts';

export interface UndoState {
  id: number;
  message: string;
}

interface Props {
  undo: UndoState | null;
  onUndo: () => void;
  onDismiss: () => void;
}

const DWELL_MS = 8000;

export default function UndoToast({ undo, onUndo, onDismiss }: Props): JSX.Element {
  const { t } = useTranslation();
  const [held, setHeld] = useState(false);
  const dismiss = useRef(onDismiss);
  dismiss.current = onDismiss;
  useEffect(() => {
    if (!undo || held) return;
    const timer = window.setTimeout(() => dismiss.current(), DWELL_MS);
    return () => window.clearTimeout(timer);
  }, [undo, held]);
  useEffect(() => setHeld(false), [undo?.id]);

  // The live region is always present, so a new message is announced when it appears.
  return (
    <div className="toast-region" role="status" aria-live="polite">
      {undo && (
        <div
          key={undo.id}
          className="toast"
          onPointerEnter={() => setHeld(true)}
          onPointerLeave={() => setHeld(false)}
          onFocus={() => setHeld(true)}
          onBlur={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget)) setHeld(false);
          }}
        >
          <p className="toast-message">{undo.message}</p>
          <button
            type="button"
            className="toast-action"
            aria-keyshortcuts={ariaShortcut('Z')}
            onClick={onUndo}
          >
            {t('undo.action')}
            <Keys keys={shortcutKeys('Z')} />
          </button>
          <button
            type="button"
            className="toast-close"
            aria-label={t('undo.dismiss')}
            onClick={onDismiss}
          >
            <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
              <path d="M4 4l8 8M12 4l-8 8" />
            </svg>
          </button>
        </div>
      )}
    </div>
  );
}
