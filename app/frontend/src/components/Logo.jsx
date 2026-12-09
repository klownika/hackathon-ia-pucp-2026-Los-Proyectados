export default function Logo({ size = 44 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" role="img" aria-label="Pulso de Ladera" className="logo">
      <defs>
        <linearGradient id="logo-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#7FD3F2" />
          <stop offset="1" stopColor="#1E5E91" />
        </linearGradient>
        <linearGradient id="logo-snow" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#FFFFFF" />
          <stop offset="1" stopColor="#BFE4F6" />
        </linearGradient>
        <clipPath id="logo-clip">
          <rect x="2" y="2" width="44" height="44" rx="14" />
        </clipPath>
      </defs>
      <rect x="2" y="2" width="44" height="44" rx="14" fill="url(#logo-sky)" />
      <g clipPath="url(#logo-clip)">
        <path d="M2 34 L13 22 L19 27 L27 12 L35 22 L46 16 L46 46 L2 46 Z" fill="url(#logo-snow)" opacity=".95" />
        <path d="M27 12 L31 18 L28.5 17 L27 19 L25 16.5 Z" fill="#fff" />
        <path d="M2 38h44M2 42h44M10 34v12M18 30v16M26 30v16M34 30v16" stroke="#9ED6F0" strokeWidth=".8" opacity=".9" />
        <path d="M4 30 H12 L15 26 L18 33 L21 22 L24 30 H30 L32 27 L34 30 H44" fill="none" stroke="#F09A6E" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      </g>
      <rect x="2.5" y="2.5" width="43" height="43" rx="13.5" fill="none" stroke="rgba(255,255,255,.75)" />
    </svg>
  )
}
