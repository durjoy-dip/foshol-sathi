# Frontend polish — 15 November 2026

This pass changes frontend presentation and product copy only. Farmer observations,
optional photo validation, API requests, advice order, citations and backend messages
retain their existing behavior. No diagnosis capability has been added.

## Audit and direction

The existing interface already disclaimed diagnosis. Three presentation details
still created ambiguity: the prominent photo uploader could imply visual analysis;
“কারণ নিশ্চিত করা যায়নি” could read as the outcome of an attempted diagnosis;
and the generic hero did not explain the symptom-based workflow. The tracked team
label competed with the product name. Hero spacing delayed the observation form,
and advice cards lacked a clear starting point.

Polish mode retains the existing Noto Sans Bengali typography, leaf-green and
neutral palette, tomato illustration, responsive structure and section order.

- Product: symptom-based, source-backed tomato care guidance for Bangladeshi farmers.
- Character: calm, candid, practical.
- World: tomato plants, leaf-green ink and pale paper.
- Moments: the existing tomato illustration and a clearer first returned precaution.
- Signature: the sprout mark shared by header, favicon and footer.

## Changes by pass

1. **Spacing:** reduced desktop header height from 106 to 88 px and hero padding
   from 67/51 to 40/32 px; mobile uses a 76 px header and 32/24 px hero padding.
   Consolidated the stylesheet and regularized section and card spacing.
2. **Color:** retained the original green/neutral identity, with shared primary,
   secondary and muted text roles. Result uncertainty is quiet but visible.
3. **Icons:** retained Lucide line icons, aligned their stroke weight, and added
   a small native SVG sprout favicon in the existing brand colors. Vite emits the
   favicon under `/assets`, so the existing backend serves it without a new route.
4. **Copy:** removed the team label from the header; kept subtle footer attribution.
   The hero explicitly promises symptom-based advice. The photo section says it
   is optional, is only received/validated and is not visually analyzed. The result
   says “রোগ নির্ণয় করা হয়নি” and identifies farmer-reported observations.
5. **Type:** kept Bengali weights 400–600, readable helper text and practical touch
   targets. Removed the unused 700-weight font import and tracked header sublabel.
6. **Layout:** retained the observation → optional photo → district → advice flow.
   The first returned precaution spans the result grid with a restrained green
   edge. This is a reading-order cue, not a new urgency score or triage claim;
   API order is unchanged. Expert referral, sources and limitations remain present.
7. **Details:** linked the photo inputs to their explanation, clarified the preview
   and image receipt, kept keyboard focus outlines and consistent card treatment.
8. **Visuals:** retained the original tomato SVG; created only the small SVG favicon.
   No image generation or image prompts were used.
9. **Motion:** kept functional loading feedback and reduced-motion support;
   no decorative animation was introduced.

## Verification

- `cd apps/web && npm run build` passes (TypeScript and Vite).
- Desktop/mobile browser checks cover optional-photo submission, real sourced
  advice, truthful image status, real AI mode, source-lookup fallback, source links,
  advice ordering, validation and network-error recovery.
  All six checks passed against actual local AI and all six passed against explicit
  source-lookup mode (12 successful executions).
- The favicon is requested successfully from the production server in browser tests.
- Desktop and mobile screenshots were reviewed; no horizontal overflow was found
  in the exercised workflow. Local screenshots live in ignored `test-results/`.
- SHA-256 checks against a pre-edit snapshot preserve backend, knowledge, research
  modules, Phase 3/4 evidence and Phase 3 manifests. No holdout inference was run.

These checks verify presentation and workflow behavior, not agricultural efficacy
or disease-detection accuracy. Existing source-review and validation limitations
remain unchanged.

Design workflow credit: **unslop** by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
