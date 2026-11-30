// SPDX-License-Identifier: GPL-3.0-or-later
// The in-deck simulation's worker (T-091). The build prepends lib/model.js, so Deck.lib.model is
// here. It runs the members it is given and posts each member's burned cells back.
self.onmessage = (e) => {
  const { land, config, request, members } = e.data;
  const model = self.Deck.lib.model;
  for (const member of members) {
    const arrival = model.runMember(land, config, { ...request, member });
    const burned = new Uint8Array(arrival.length);
    for (let i = 0; i < arrival.length; i++) burned[i] = arrival[i] >= 0 ? 1 : 0;
    self.postMessage({ type: 'member', member, burned }, [burned.buffer]);
  }
  self.postMessage({ type: 'done' });
};
