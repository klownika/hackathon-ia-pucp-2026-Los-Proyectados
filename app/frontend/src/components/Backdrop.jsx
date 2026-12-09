export default function Backdrop() {
  return (
    <svg className="backdrop" aria-hidden="true" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice">
      <defs>
        <radialGradient id="bg-sun" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#fff" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </radialGradient>
      </defs>
      <circle className="glow" cx="1180" cy="150" r="190" fill="url(#bg-sun)" opacity="0.9" />
      <path d="M0 470 L140 380 L250 420 L360 330 L450 400 L560 250 L610 300 L660 215 L760 330 L880 300 L980 360 L1090 290 L1200 350 L1320 300 L1440 360 L1440 560 L0 560 Z" fill="#EEF8FF" />
      <path d="M560 250 L610 300 L585 298 L560 318 L540 290 Z M660 215 L720 285 L690 280 L662 300 L640 262 Z M360 330 L400 365 L375 362 L355 375 Z M1090 290 L1130 325 L1105 322 L1085 336 Z" fill="#C9E4F5" />
      <path d="M0 520 C200 500 360 530 560 512 S1000 500 1440 520 L1440 560 L0 560 Z" fill="#D8EDF9" />
      <path d="M0 760 C300 730 600 780 900 750 S1300 740 1440 760 L1440 900 L0 900 Z" fill="#81C2EA" />
    </svg>
  )
}
