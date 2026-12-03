// SPDX-License-Identifier: GPL-3.0-or-later
// Command menu (Ctrl/Cmd+K): a modal dialog with a filter field and a list of commands.
// The field keeps focus; arrow keys move the highlight, Enter runs it, Escape closes.
import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Keys } from './shortcuts';

export interface Command {
  id: string;
  group: string;
  label: string;
  keys?: string[];
  disabled?: boolean;
  run: () => void;
}

interface Props {
  commands: Command[];
  onClose: () => void;
}

const normalise = (value: string): string =>
  value.toLocaleLowerCase().normalize('NFD').replace(/\p{M}/gu, '');

export default function CommandMenu({ commands, onClose }: Props): JSX.Element {
  const { t } = useTranslation();
  const dialog = useRef<HTMLDialogElement>(null);
  const listId = useId();
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const visible = useMemo(() => {
    const words = normalise(query).split(/\s+/).filter(Boolean);
    return commands.filter((command) => {
      const text = normalise(`${command.group} ${command.label}`);
      return words.every((word) => text.includes(word));
    });
  }, [commands, query]);
  const enabled = visible.filter((command) => !command.disabled);
  const current = enabled[Math.min(active, enabled.length - 1)];

  useEffect(() => {
    const element = dialog.current;
    // The control that opened the menu gets focus back when it closes, unless the chosen
    // command has already moved focus somewhere else (a field, the map).
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (element && !element.open) element.showModal?.();
    return () => {
      element?.close?.();
      const focused = document.activeElement;
      const lost = !focused || focused === document.body || element?.contains(focused);
      if (lost && opener?.isConnected && opener !== document.body) opener.focus();
    };
  }, []);
  useEffect(() => setActive(0), [query]);
  useEffect(() => {
    if (!current) return;
    document.getElementById(`${listId}-${current.id}`)?.scrollIntoView?.({ block: 'nearest' });
  }, [current, listId]);

  function choose(command: Command | undefined): void {
    if (!command || command.disabled) return;
    onClose();
    command.run();
  }

  let lastGroup = '';
  return (
    <dialog
      ref={dialog}
      className="command-menu"
      aria-label={t('commands.title')}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        // A click on the backdrop lands on the dialog element itself.
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="command-panel">
        <input
          className="command-input"
          type="text"
          role="combobox"
          aria-expanded="true"
          aria-controls={listId}
          aria-activedescendant={current ? `${listId}-${current.id}` : undefined}
          aria-label={t('commands.search')}
          placeholder={t('commands.search')}
          autoComplete="off"
          spellCheck={false}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
              event.preventDefault();
              if (!enabled.length) return;
              const step = event.key === 'ArrowDown' ? 1 : -1;
              const index = enabled.indexOf(current!);
              setActive((index + step + enabled.length) % enabled.length);
            } else if (event.key === 'Enter') {
              event.preventDefault();
              choose(current);
            }
          }}
        />
        <ul id={listId} className="command-list" role="listbox" aria-label={t('commands.title')}>
          {visible.map((command) => {
            const heading = command.group !== lastGroup;
            lastGroup = command.group;
            return (
              <li
                key={command.id}
                id={`${listId}-${command.id}`}
                role="option"
                aria-selected={command === current}
                aria-disabled={command.disabled || undefined}
                className={`command-item${command === current ? ' is-active' : ''}${heading ? ' starts-group' : ''}`}
                data-group={heading ? command.group : undefined}
                onPointerMove={() => {
                  const index = enabled.indexOf(command);
                  if (index >= 0 && index !== active) setActive(index);
                }}
                onClick={() => choose(command)}
              >
                <span className="command-label">
                  <span className="command-group">{command.group}</span> {command.label}
                </span>
                {command.keys && <Keys keys={command.keys} />}
              </li>
            );
          })}
          {!visible.length && <li className="command-empty">{t('commands.empty')}</li>}
        </ul>
        <p className="command-help">{t('commands.help')}</p>
      </div>
    </dialog>
  );
}
