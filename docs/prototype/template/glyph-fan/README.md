# Glyph Fan Motion Template

Live demo: https://kedhar-components.pages.dev/#glyph-fan-motion-template

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # production build in dist/
```

The template is `src/components/ui/glyph-fan-motion-template.tsx`; `src/App.tsx` renders it.
React + Vite + Tailwind CSS v4.

License: MIT. Author: Kedhareswer Naidu (https://kedhar.pages.dev).

---

A scroll story for Kedhareswer in six scenes. Pixel icons turn into letters, art cards scatter and fan out, a tiny device chip grows into a sky you dive into, a sentence tumbles past in the dark, and client notes fly up out of it.

**The scenes:**

1. **Intro (about 9 s, on load).**
   - The nav fades in, link by link.
   - A pixel paper plane loops in from the left and lands where the headline starts.
   - A row of pixel icons pops in behind it (folder, bunny, floppy, lock, monitor and more).
   - A pile of eight art cards rises from below.
   - Then, left to right and one at a time, each icon folds away and its letter springs up, until the headline reads **Interfaces in Motion**. The row re-centres as each letter takes its own width.
2. **Scatter.** As you scroll, the headline lifts away and the cards fly apart to the edges of the screen. A second headline writes itself in word by word, two-tone: "From sketch [device chip] to component / shipped through real code". A line about Kedhareswer and a "View all work" button follow.
3. **Fan.** The scattered cards gather into a wide arc at the bottom. The arc turns as you keep scrolling, and new cards come in from the right.
4. **Sky and dive.** The device chip inside the headline grows into a full-screen sky, with the device turning slowly in it. "Not just mockups" and "Real components that run" blur in at opposite corners. Then the camera pushes into the device's screen until it goes black.
5. **The sentence.** On black, one long line slides past: "Designing motion that guides people. Crafting precise and playful interface experiences. Kedhareswer – is an independent creative developer…". Letters arrive jumbled at the right edge and settle into place as they travel. Stickers and glossy 3D icons pop in along the way: an arrow, a globe, eyes, blobs, a smiley "o", a head, a sparkle and a ring.
6. **Notes.** "The work speaks. Clients agree." Crumpled sticky notes from Client 1–5 fly up out of the dark, tilting in 3D, and land in a loose stack. The first three leave upward to make room for the last two.

Scroll input is eased, so every scroll-driven scene glides instead of snapping. With `prefers-reduced-motion` the intro is skipped (the finished headline shows at once), letters don't tumble, transitions are instant and scroll is followed directly.

```tsx
import GlyphFanMotionTemplate from "@/components/ui/glyph-fan-motion-template"

export default function Page() {
  return <GlyphFanMotionTemplate email="you@example.com" />
}
```

## Props

| Prop | Default | |
|---|---|---|
| `height` | `"100svh"` | Height of one screen. Every pinned scene is this tall. Use a definite length, never a percentage. |
| `name` | `"Kedhareswer"` | Used in the second headline's line, the sentence and the first note. |
| `email` | `""` | Address for "Say hello" and Contact. Without one, both links jump to the notes. |
| `headline` | `"Interfaces in Motion"` | The intro headline. Every non-space character starts as a pixel icon. |
| `playIntro` | `true` | Play the plane, the icon row and the card rise on load. |
| `assetBase` | the hosted folder | Where `card-*.webp`, `device.webp` and `icon-*.webp` live. |
| `className`, `style` | | Passed to the root. |

## Notes

- The page scrolls the window. The three scenes are sticky stages inside tall tracks, so give the template the page rather than a scrolling box.
- The light scenes use the theme tokens (`--color-background`, `--color-foreground`, `--color-muted-foreground`) and follow dark mode. The sky, the sentence and the notes keep their own colours.
- The device, the sky panel and the cards are laid out at their on-screen size every frame. Nothing is enlarged with `transform: scale`, so nothing pixelates.
- No dependencies beyond React. The pictures (eight card artworks, the device cut-out and nine glossy icon cut-outs) were generated with ChatGPT and are served from `assetBase`.
