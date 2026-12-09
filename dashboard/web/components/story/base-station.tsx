/** Own drawing, replaces the template's device picture. Aspect 715:986. The dark display sits at the
 *  fractions the dive scene aims at (x .108, y .065, w .845, h .462). Decorative only. */
export function BaseStationSvg() {
  const legs = [
    [300, 556, 170, 986],
    [415, 556, 545, 986],
  ];
  const braces = [
    [250, 700, 465, 700],
    [212, 840, 503, 840],
    [250, 700, 503, 840],
    [465, 700, 212, 840],
  ];
  return (
    <svg viewBox="0 0 715 986" width="100%" height="100%" aria-hidden="true" focusable="false">
      <g stroke="#1b2a4a" strokeWidth="12" strokeLinecap="round" fill="none">
        {legs.map((l, i) => (
          <line key={i} x1={l[0]} y1={l[1]} x2={l[2]} y2={l[3]} />
        ))}
        {braces.map((l, i) => (
          <line key={i} x1={l[0]} y1={l[1]} x2={l[2]} y2={l[3]} strokeWidth="7" />
        ))}
      </g>
      <rect x="40" y="36" width="635" height="520" rx="44" fill="#e8edf5" stroke="#1b2a4a" strokeWidth="10" />
      <rect x="77" y="64" width="604" height="456" rx="22" fill="#0b1220" />
      <g stroke="#5fd0e0" strokeWidth="14" strokeLinecap="round" fill="none" opacity="0.7">
        <path d="M280 340 a110 110 0 0 1 160 0" />
        <path d="M230 290 a180 180 0 0 1 260 0" />
        <path d="M180 240 a250 250 0 0 1 360 0" />
      </g>
      <circle cx="360" cy="390" r="18" fill="#5fd0e0" />
      <g fill="#2a9a5a">
        <circle cx="110" cy="538" r="7" />
        <circle cx="140" cy="538" r="7" />
      </g>
      <circle cx="170" cy="538" r="7" fill="#e39a12" />
    </svg>
  );
}
