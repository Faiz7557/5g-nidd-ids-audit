/*
 * Styles ported from the Glyph Fan Motion template (class prefix gf- renamed to ns- so they never meet the app's own .gf-* shell rules).
 *
 * MIT License
 *
 * Copyright (c) 2026 Kedhareswer Naidu
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */

// Paper-grain texture for the notes (template, unchanged).
const PAPER =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='320' height='420'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.012' numOctaves='4' seed='4'/%3E%3CfeDiffuseLighting lighting-color='%23fff' surfaceScale='2.2'%3E%3CfeDistantLight azimuth='225' elevation='58'/%3E%3C/feDiffuseLighting%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")";

/** Black scenes: text #fff on #000 = 21:1, grey words #8a8a8a on #000 = 5.9:1 (04 §1: at least 4.5:1). */
export const STORY_CSS =
  ".ns-root{--ns-top:65px;--ns-h:calc(100svh - var(--ns-top));position:relative;width:var(--bleed-w,100%);margin-left:var(--bleed-ml,0);color:var(--ink);background:var(--ground);-webkit-font-smoothing:antialiased;overflow-x:clip}" +
  ".ns-root *,.ns-root *::before,.ns-root *::after{box-sizing:border-box}" +
  ".ns-root :where(h1,h2,p,figure,blockquote){margin:0;padding:0;font:inherit}" +
  ".ns-root :where(a){color:inherit;text-decoration:none}" +
  ".ns-anchor{position:absolute;left:0;width:1px;height:1px;scroll-margin-top:var(--ns-top);pointer-events:none}" +
  /* light stage */
  ".ns-trackA{position:relative;height:calc(var(--ns-h) * 7.2)}" +
  ".ns-stageA{position:sticky;top:var(--ns-top);height:var(--ns-h);overflow:hidden;background:var(--ground)}" +
  ".ns-h1{position:absolute;z-index:20;left:0;right:0;top:calc(var(--ns-h) * .44);text-align:center;font-size:clamp(30px,7.8vw,150px);font-weight:500;letter-spacing:-.035em;line-height:1.1;white-space:nowrap;will-change:transform}" +
  ".ns-h1row{display:inline-block;margin-top:-.55em}" +
  ".ns-h1meas{position:absolute;left:0;top:0;visibility:hidden;white-space:pre}" +
  ".ns-h1meas span{display:inline-block}" +
  ".ns-slot{position:relative;display:inline-block;text-align:left;height:1.1em;vertical-align:top;transition:width .42s cubic-bezier(.25,.9,.25,1)}" +
  ".ns-slot.ns-now,.ns-slot.ns-now *{transition:none !important}" +
  ".ns-ic{position:absolute;left:50%;top:50%;width:.78em;height:.78em;transform:translate(-50%,-46%) scale(0) rotate(-25deg);opacity:0;transition:transform .34s cubic-bezier(.34,1.56,.64,1),opacity .16s}" +
  ".ns-ic svg{width:100%;height:100%;display:block}" +
  ".ns-slot[data-s='1'] .ns-ic{transform:translate(-50%,-46%) scale(1) rotate(0deg);opacity:1}" +
  ".ns-slot[data-s='2'] .ns-ic{transform:translate(-50%,-46%) scale(.15) rotate(35deg);opacity:0;transition:transform .26s ease-in,opacity .2s ease-in}" +
  ".ns-ch{display:inline-block;opacity:0;transform:translateY(.12em) scaleY(.4) rotate(10deg);transform-origin:50% 80%;transition:opacity .22s ease .08s,transform .4s cubic-bezier(.34,1.56,.64,1) .08s}" +
  ".ns-slot[data-s='2'] .ns-ch{opacity:1;transform:translateY(0) scaleY(1) rotate(0deg)}" +
  ".ns-plane{position:absolute;z-index:21;left:0;top:0;opacity:0;pointer-events:none;color:var(--ink)}" +
  ".ns-plane svg{width:100%;height:100%;display:block}" +
  /* finding cards (HTML from data, replace the template's pictures) */
  ".ns-card{position:absolute;z-index:10;left:0;top:0;width:var(--ns-cw,240px);aspect-ratio:3/4;border-radius:calc(var(--ns-cw,240px) * .06);border:2px solid var(--line-2);padding:calc(var(--ns-cw,240px) * .08);display:flex;flex-direction:column;justify-content:space-between;background:var(--panel-2);color:var(--ink);box-shadow:0 1px 1px rgba(0,0,0,.08),0 18px 36px -14px rgba(0,0,0,.35);will-change:transform;backface-visibility:hidden;font-size:calc(var(--ns-cw,240px) * .075);line-height:1.2}" +
  ".ns-card[data-tone='1']{background:var(--leak-soft);border-color:var(--leak)}" +
  ".ns-card[data-tone='2']{background:var(--fail-soft);border-color:var(--fail)}" +
  ".ns-card[data-tone='3']{background:#e9f1fc;border-color:#257de0}" +
  ".ns-card[data-tone='4']{background:#fdeee5;border-color:#f47230}" +
  ".ns-card[data-tone='5']{background:#fdf3d6;border-color:#f2a600}" +
  ".ns-cico{display:block;width:26%;aspect-ratio:1}" +
  ".ns-ctitle{font-weight:600;letter-spacing:-.01em}" +
  ".ns-cval{font-family:var(--font-plex-mono),ui-monospace,monospace;font-weight:600;font-size:2.1em;letter-spacing:-.03em;line-height:1}" +
  ".ns-ctag{align-self:flex-start;border-radius:6px;background:var(--info-soft);color:var(--info-ink);padding:.15em .6em;font-size:.8em;font-weight:600}" +
  /* second headline + the two text layers under it */
  ".ns-h2wrap{position:absolute;z-index:30;left:50%;top:calc(var(--ns-h) * .47);transform:translate(-50%,-50%);width:min(92%,900px);text-align:center;pointer-events:none}" +
  ".ns-h2wrap a{pointer-events:auto}" +
  ".ns-h2{font-size:clamp(24px,3.7vw,64px);font-weight:500;letter-spacing:-.03em;line-height:1.08}" +
  ".ns-l{display:block}" +
  ".ns-rv{display:inline-block;opacity:0;filter:blur(6px);transform:translateY(.25em);transition:opacity .5s ease,filter .5s ease,transform .6s cubic-bezier(.2,.8,.2,1);transition-delay:0s}" +
  ".ns-on .ns-rv{opacity:1;filter:blur(0);transform:translateY(0);transition-delay:calc(var(--d) * 70ms)}" +
  ".ns-g{color:var(--ink-3)}" +
  ".ns-chip{position:relative;display:inline-block !important;width:1.18em;height:.92em;vertical-align:-.12em;border-radius:.2em;overflow:hidden}" +
  ".ns-chip.ns-gone{visibility:hidden}" +
  ".ns-chip .ns-bs{position:absolute;left:50%;top:50%;height:84%;aspect-ratio:715/986;transform:translate(-50%,-50%)}" +
  ".ns-sky{position:absolute;inset:0;background:linear-gradient(180deg,#244575 0%,#2f5a96 55%,#3a69a8 100%)}" +
  ".ns-subs{display:grid;justify-items:center;margin-top:14px}" +
  ".ns-layer{grid-area:1/1;display:flex;flex-direction:column;align-items:center;gap:14px;opacity:0;visibility:hidden;transition:opacity .45s ease,visibility 0s .45s}" +
  ".ns-layer.ns-show{opacity:1;visibility:visible;transition-delay:0s}" +
  ".ns-sub{max-width:44em;font-size:clamp(13px,1.05vw,16px);color:var(--ink-2);letter-spacing:0;line-height:1.5}" +
  ".ns-lnk{color:var(--ink) !important;font-weight:600;text-decoration:underline !important;text-underline-offset:3px}" +
  ".ns-big{font-family:var(--font-plex-mono),ui-monospace,monospace;font-weight:600;font-size:clamp(28px,3.4vw,52px);letter-spacing:-.03em;line-height:1;color:var(--ink)}" +
  ".ns-ltitle{font-size:12.5px;font-weight:500;color:var(--ink-3)}" +
  ".ns-panel{position:absolute;z-index:50;left:0;top:0;width:0;height:0;opacity:0;overflow:hidden;pointer-events:none}" +
  ".ns-devwrap{position:absolute;inset:0;perspective:1400px}" +
  ".ns-dev{position:absolute;left:0;top:0;filter:drop-shadow(0 30px 40px rgba(10,20,50,.45))}" +
  ".ns-devscreen{position:absolute;left:10.8%;top:6.5%;width:84.5%;height:46.2%;border-radius:3%;background:linear-gradient(160deg,#262626,#060606 60%);opacity:0}" +
  ".ns-skytext{position:absolute;z-index:55;inset:0;pointer-events:none;color:#fff;letter-spacing:-.02em;line-height:1.15}" +
  ".ns-skytext p{position:absolute;max-width:min(46ch,86%);font-size:clamp(16px,2.3vw,38px);font-weight:500}" +
  ".ns-st1{left:var(--gut,24px);top:var(--gut,24px)}" +
  ".ns-st2{right:var(--gut,24px);bottom:var(--gut,24px);text-align:right}" +
  ".ns-skytext span{opacity:0;filter:blur(8px);transform:translateY(.3em);transition:opacity .55s ease,filter .55s ease,transform .6s cubic-bezier(.2,.8,.2,1)}" +
  ".ns-skytext .ns-blk{display:block}" +
  ".ns-skytext.ns-on span{opacity:1;filter:blur(0);transform:translateY(0)}" +
  ".ns-skytext.ns-on .ns-st2 span{transition-delay:.25s}" +
  ".ns-skytext .ns-g2{color:rgba(255,255,255,.82);font-weight:400}" +
  ".ns-skytext a{pointer-events:auto;color:#fff !important;text-decoration:underline !important;text-underline-offset:4px;font-weight:600}" +
  ".ns-skytext small{display:block;margin-top:.4em;font-size:.5em;color:rgba(255,255,255,.88);letter-spacing:0}" +
  ".ns-blackout{position:absolute;z-index:60;inset:0;background:#000;opacity:0;pointer-events:none}" +
  /* black: the sentence */
  ".ns-trackB{position:relative;height:calc(var(--ns-h) * 5);background:#000}" +
  ".ns-stageB{position:sticky;top:var(--ns-top);height:var(--ns-h);overflow:hidden;background:#000;color:#fff}" +
  ".ns-ring{position:absolute;width:calc(var(--ns-h) * (.6 + var(--i) * .18));aspect-ratio:1;border-radius:50%;border:1px solid rgba(255,255,255,.07);top:calc(var(--ns-h) * (.08 + var(--i) * .17));left:calc(30% + var(--i) * 26%);pointer-events:none}" +
  ".ns-line{position:absolute;left:0;top:50%;white-space:nowrap;font-size:clamp(30px,5.2vw,88px);font-weight:500;letter-spacing:-.03em;line-height:1.08;will-change:transform}" +
  ".ns-w{display:inline-block;white-space:nowrap}" +
  ".ns-stageB .ns-line>*{opacity:0;transition:opacity .7s ease}" +
  ".ns-stageB.ns-in .ns-line>*{opacity:1}" +
  ".ns-c{display:inline-block}" +
  ".ns-w.ns-gw{color:#8a8a8a}" +
  ".ns-w.ns-ww{color:#fff}" +
  ".ns-pop{display:inline-block;vertical-align:middle;transform:translateY(var(--dy,0)) scale(0) rotate(-30deg);opacity:0;transition:transform .5s cubic-bezier(.34,1.56,.64,1),opacity .2s}" +
  ".ns-pop.ns-on{transform:translateY(var(--dy,0)) scale(1) rotate(0deg);opacity:1}" +
  ".ns-icon svg{display:block}" +
  ".ns-stkgroup{position:relative;display:inline-block;height:1em;vertical-align:middle}" +
  ".ns-stkpos{position:absolute;width:0;height:0}" +
  ".ns-stk{position:absolute;left:0;top:0;display:inline-block;padding:.32em .7em;border-radius:.3em;font-size:.4em;line-height:1;font-weight:600;letter-spacing:0;color:#141414;white-space:nowrap;box-shadow:0 2px 0 rgba(0,0,0,.25);transform:translateY(-50%) rotate(var(--r)) scale(0);opacity:0;transition:transform .5s cubic-bezier(.34,1.56,.64,1),opacity .2s}" +
  ".ns-stk.ns-on{transform:translateY(-50%) rotate(var(--r)) scale(1);opacity:1}" +
  ".ns-pill{letter-spacing:0;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:8px;background:#fff;color:#000 !important;font-size:12.5px;font-weight:600;white-space:nowrap}" +
  ".ns-pill b{font-weight:600;transition:transform .25s}" +
  ".ns-ttlcta{position:absolute;z-index:5;right:var(--gut,24px);bottom:var(--gut,24px);opacity:0;transition:opacity .5s ease}" +
  ".ns-stageB.ns-in .ns-ttlcta{opacity:1}" +
  /* notes */
  ".ns-trackC{position:relative;height:calc(var(--ns-h) * 4);background:#000}" +
  ".ns-stageC{position:sticky;top:var(--ns-top);height:var(--ns-h);overflow:hidden;background:#000;color:#fff;perspective:1200px}" +
  ".ns-ringC{left:8%;top:40%}" +
  ".ns-nhead{position:absolute;z-index:30;left:0;right:0;top:calc(var(--ns-h) * .1);padding:0 var(--gut,24px);text-align:center;font-size:clamp(22px,3.3vw,56px);font-weight:500;letter-spacing:-.03em;line-height:1.08}" +
  ".ns-nhead2{position:absolute;z-index:30;left:0;right:0;top:calc(var(--ns-h) * .08);display:flex;flex-direction:column;align-items:center;gap:14px;padding:0 var(--gut,24px);text-align:center;font-size:clamp(22px,3.3vw,56px);font-weight:500;letter-spacing:-.03em;line-height:1.08;opacity:0;pointer-events:none;transition:opacity .4s ease}" +
  ".ns-nhead2.ns-on{opacity:1;pointer-events:auto}" +
  ".ns-nhead.ns-on .ns-rv{opacity:1;filter:blur(0);transform:translateY(0);transition-delay:calc(var(--d) * 80ms)}" +
  ".ns-gw3{color:#8a8a8a}" +
  ".ns-note{position:absolute;z-index:20;left:0;top:0;width:var(--ns-nw,260px);aspect-ratio:1/1.3;padding:calc(var(--ns-nw,260px) * .075);display:flex;flex-direction:column;justify-content:space-between;color:#161616;background:" + PAPER + ",var(--nc);background-size:cover;background-blend-mode:multiply;box-shadow:0 30px 50px -20px rgba(0,0,0,.6);transform-origin:50% 100%;opacity:0;will-change:transform}" +
  ".ns-note blockquote{font-size:calc(var(--ns-nw,260px) * .066);line-height:1.28;letter-spacing:-.01em;font-weight:500}" +
  ".ns-nstat{display:flex;align-items:center;gap:.5em;font-size:calc(var(--ns-nw,260px) * .06);font-weight:600}" +
  ".ns-nnum{font-family:var(--font-plex-mono),ui-monospace,monospace;font-weight:600;font-size:calc(var(--ns-nw,260px) * .26);letter-spacing:-.04em;line-height:1}" +
  ".ns-note figcaption{display:flex;align-items:center;gap:.6em;font-size:calc(var(--ns-nw,260px) * .05);line-height:1.2}" +
  ".ns-av{display:grid;place-items:center;width:2.4em;height:2.4em;border-radius:50%;background:#161616;color:#fff;font-weight:700;font-size:.85em}" +
  "@media (hover:hover) and (pointer:fine){.ns-pill:hover b{transform:translateX(3px)}}" +
  "@media (prefers-reduced-motion:reduce){.ns-root *{transition:none !important}}";
