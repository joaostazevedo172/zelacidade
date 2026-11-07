import { useEffect, useState } from 'react'
import { api, fmtData } from '../api.js'

const ROTULOS = { texto_do_relato: 'Texto do relato', localizacao: 'Localização', foto: 'Foto', contato: 'Contato' }

export default function Transparencia() {
  const [t, setT] = useState(null)
  const [aud, setAud] = useState([])
  useEffect(() => { api.transparencia().then(setT); api.auditoria().then(setAud) }, [])

  return (
    <div className="hero">
      <section className="hero-texto reveal">
        <p className="label">Privacidade · LGPD</p>
        <h1 className="display" style={{ margin: 'var(--space-2) 0' }}>Seus dados, <em>só para resolver.</em></h1>
        <p className="lead">O que guardamos, por quanto tempo e quem vê. Tudo de acordo com a Lei 13.709/2018.</p>
        {t && (
          <dl className="lgpd">
            {Object.entries(t.dados_coletados).map(([k, v]) => <div key={k}><dt>{ROTULOS[k] || k}</dt><dd>{v}</dd></div>)}
            <div><dt>Finalidade</dt><dd>{t.finalidade}</dd></div>
            <div><dt>Decisões da IA</dt><dd>{t.decisoes_automatizadas}</dd></div>
            <div><dt>Compartilhamento</dt><dd>{t.compartilhamento}</dd></div>
          </dl>
        )}
      </section>
      <section className="card card-lg reveal reveal-1">
        <div className="card-head"><p className="label">Trilha de auditoria</p><span className="subtle">últimas 30 ações</span></div>
        {aud.length === 0 ? <div className="esqueleto" /> : (
          <ul className="timeline historico">
            {aud.map(a => (
              <li key={a.id}><time>{fmtData(a.ts)}</time><b style={{ fontWeight: 600 }}>{a.acao}</b> <span className="mono muted">{a.protocolo || ''}</span> <span className="muted">· {a.ator}</span></li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
