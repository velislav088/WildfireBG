// SPDX-License-Identifier: GPL-3.0-or-later
// Bulgarian number formatting for the motion deck (T-091): a narrow no-break space between
// thousands and a decimal comma, as the Bulgarian report writes them.
(function (root) {
  'use strict';

  const THIN = ' ';

  function bg(value, decimals = 0) {
    const [int, frac] = Math.abs(value).toFixed(decimals).split('.');
    const grouped = int.length > 3 ? int.replace(/\B(?=(\d{3})+(?!\d))/g, THIN) : int;
    return (value < 0 ? '−' : '') + grouped + (frac ? ',' + frac : '');
  }

  function range(a, b, decimals = 0) {
    return `${bg(a, decimals)}–${bg(b, decimals)}`;
  }

  const format = { bg, range };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.format = format;
  if (typeof module !== 'undefined') module.exports = format;
})(globalThis);
