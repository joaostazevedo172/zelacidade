import { useEffect, useState } from 'react'
import Relatar from './pages/Relatar.jsx'
import Acompanhar from './pages/Acompanhar.jsx'
import Painel from './pages/Painel.jsx'
import Transparencia from './pages/Transparencia.jsx'
import { Logo } from './icons.jsx'

const ABAS = [
  { id: 'relatar', rotulo: 'Relatar', comp: Relatar },
  { id: 'acompanhar', rotulo: 'Acompanhar', comp: Acompanhar },
  { id: 'painel', rotulo: 'Painel do gestor', comp: Painel },
  { id: 'transparencia', rotulo: 'Privacidade', comp: Transparencia },
]

export default function App() {
  const inicial = () => ABAS.find(a => a.id === location.hash.slice(1)) ? location.hash.slice(1) : 'relatar'
  const [aba, setAba] = useState(inicial)
  const [protocolo, setProtocolo] = useState('')

  useEffect(() => { location.hash = aba; window.scrollTo({ top: 0 }) }, [aba])
  useEffect(() => {
    const f = () => setAba(inicial())
    window.addEventListener('hashchange', f)
    return () => window.removeEventListener('hashchange', f)
  }, [])

  const Comp = ABAS.find(a => a.id === aba).comp
  const irAcompanhar = p => { setProtocolo(p); setAba('acompanhar') }

  return (
    <div className="app">
      <header className="topo">
        <div className="topo-in">
          <a className="marca" href="#relatar" onClick={e => { e.preventDefault(); setAba('relatar') }} aria-label="ZelaCidade, início">
            <span className="marca-logo"><Logo /></span>
            <span className="marca-nome">ZelaCidade</span>
          </a>
          <nav className="nav" aria-label="Seções">
            {ABAS.map(a => (
              <button key={a.id} onClick={() => setAba(a.id)} aria-current={aba === a.id ? 'page' : undefined}>{a.rotulo}</button>
            ))}
          </nav>
        </div>
      </header>
      <main key={aba}>
        <Comp irAcompanhar={irAcompanhar} protocoloInicial={protocolo} />
      </main>
      <footer>
        <div className="rodape">
          <span><b>ZelaCidade</b> · sua rua, nossa prioridade</span>
          <span>POC acadêmica · FIAP Global Solution 2026.2 · Grupo Sinapse Urbana · dados de demonstração simulados · ODS 11</span>
        </div>
      </footer>
    </div>
  )
}
