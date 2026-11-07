import { useEffect, useState } from 'react'
import Relatar from './pages/Relatar.jsx'
import Acompanhar from './pages/Acompanhar.jsx'
import Painel from './pages/Painel.jsx'
import Transparencia from './pages/Transparencia.jsx'

const ABAS = [
  { id: 'relatar', rotulo: 'Relatar problema', comp: Relatar },
  { id: 'acompanhar', rotulo: 'Acompanhar', comp: Acompanhar },
  { id: 'painel', rotulo: 'Painel do gestor', comp: Painel },
  { id: 'transparencia', rotulo: 'Privacidade', comp: Transparencia },
]

export default function App() {
  const inicial = () => ABAS.find(a => a.id === location.hash.slice(1)) ? location.hash.slice(1) : 'relatar'
  const [aba, setAba] = useState(inicial)
  const [protocolo, setProtocolo] = useState('')

  useEffect(() => { location.hash = aba }, [aba])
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
        <div className="marca">
          <span className="logo" aria-hidden>◆</span>
          <div>
            <strong>ZelaCidade</strong>
            <small>sua rua, nossa prioridade</small>
          </div>
        </div>
        <nav aria-label="Seções">
          {ABAS.map(a => (
            <button key={a.id} className={aba === a.id ? 'ativo' : ''} onClick={() => setAba(a.id)}
              aria-current={aba === a.id ? 'page' : undefined}>{a.rotulo}</button>
          ))}
        </nav>
      </header>
      <main>
        <Comp irAcompanhar={irAcompanhar} protocoloInicial={protocolo} />
      </main>
      <footer>POC acadêmica — FIAP Global Solution 2026.2 · Dados de demonstração identificados como simulados · ODS 11</footer>
    </div>
  )
}
