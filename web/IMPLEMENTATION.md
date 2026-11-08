# T-003 implementation plan

Spec: agents/tasks/active/T-003-web-map-skeleton.md. Gate: none.
Goal: map click, wind controls, submission, cancellable status polling and a placeholder.
Use the accepted React 18, Vite, TypeScript strict, Leaflet and react-i18next stack.

1. Test API HTTP payload/error behavior and mock lifecycle, and polling backoff/abort.
   Implement src/api/{client,mock,poll,types}.ts; all fetch calls stay here.
2. Test form validation, selected coordinates, run status, errors and placeholder with
   Testing Library. Implement App.tsx and one MapView.tsx owning Leaflet.
3. Guard visible JSX text/accessible labels through a TypeScript AST test. Populate
   English i18n keys including attribution and Leaflet controls. No saved runs/results.
4. Run lint, typecheck, tests and build; manually check the real map at 360px and desktop.
   Independent review, criterion/test mapping, template PR, green CI, REST merge.

Review focus: polling cleanup, replacement runs, unknown errors, invalid numeric fields,
small-screen overflow, and map lifecycle under React StrictMode.

T-002 merged as #19; its completed brief moves to done in this branch.

Progress: lint, typecheck, 11 Vitest tests and production build pass. Isolated
Chromium QA exercised real map clicks, wind, status and placeholder at desktop
and 360px; scrollWidth equals viewport width and no page errors. Shared CUA host
was unavailable. Independent review found no polling/lifecycle defect. Strengthened
the i18n AST guard with a failing-then-passing expression-literal regression.
