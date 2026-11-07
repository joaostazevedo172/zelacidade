import { useEffect, useState } from 'react'
import { api, fmtData } from '../api.js'

export default function Transparencia() {
  const [t, setT] = useState(null)
  const [aud, setAud] = useState([])
  useEffect(() => { api.transparencia().then(setT); api.auditoria().then(setAud) }, [])
  if (!t) return <p className="cartao">Carregando…</p>
  return (
    <div className="grade2">
      <section className="cartao">
        <h1>Como cuidamos dos seus dados</h1>
        <p className="sutil">Em conformidade com a LGPD (Lei 13.709/2018).</p>
        <dl className="lgpd">
          {Object.entries(t.dados_coletados).map(([k, v]) => (<div key={k}><dt>{k.replaceAll('_', ' ')}</dt><dd>{v}</dd></div>))}
          <div><dt>finalidade</dt><dd>{t.finalidade}</dd></div>
          <div><dt>decisões automatizadas</dt><dd>{t.decisoes_automatizadas}</dd></div>
          <div><dt>compartilhamento</dt><dd>{t.compartilhamento}</dd></div>
        </dl>
      </section>
      <section className="cartao">
        <h3>Trilha de auditoria (últimas ações)</h3>
        <ul className="historico">
          {aud.map(a => <li key={a.id}><time>{fmtData(a.ts)}</time> <b>{a.acao}</b> <span className="mono">{a.protocolo || ''}</span> <span className="sutil">por {a.ator}</span></li>)}
        </ul>
      </section>
    </div>
  )
}
