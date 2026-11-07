// Ícones em linha (traço 1.75, estilo único em todo o app)
const base = { width: 16, height: 16, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.75, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true }

export const Logo = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden>
    <rect x="4" y="4" width="16" height="16" rx="4" transform="rotate(45 12 12)" fill="var(--accent)" />
    <rect x="9" y="9" width="6" height="6" rx="1.5" transform="rotate(45 12 12)" fill="var(--surface)" />
  </svg>
)
export const Seta = () => <svg {...base}><path d="M5 12h14M13 6l6 6-6 6" /></svg>
export const Brilho = () => <svg {...base}><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" /></svg>
export const Escudo = () => <svg {...base}><path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z" /><path d="M9 12l2 2 4-4" /></svg>
export const Camera = () => <svg {...base}><path d="M4 8h3l2-3h6l2 3h3v11H4z" /><circle cx="12" cy="13" r="3.5" /></svg>
export const Pin = () => <svg {...base}><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z" /><circle cx="12" cy="9.5" r="2.5" /></svg>
export const Alerta = () => <svg {...base}><path d="M12 4l9 16H3z" /><path d="M12 10v4M12 17.5v.5" /></svg>
export const Busca = () => <svg {...base}><circle cx="11" cy="11" r="6.5" /><path d="M20 20l-4-4" /></svg>
