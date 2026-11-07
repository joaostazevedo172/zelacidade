import { useEffect, useState } from 'react'
import { api, CATEGORIAS, fmtData } from '../api.js'

const PASSOS = ['RECEBIDA', 'ENCAMINHADA', 'EM_EXECUCAO', 'CONCLUIDA']
const NOMES = { RECEBIDA: 'Recebida', ENCAMINHADA: 'Encaminhada', EM_EXECUCAO: 'Em execução', CONCLUIDA: 'Concluída', ESCALADA: 'Escalada (prazo vencido)' }

export default function Acompanhar({ protocoloInicial }) {
  const [p, setP] = useState(protocoloInicial || '')
  const [d, setD] = useState(null)
  const [erro, setErro] = useState('')

  const buscar = async proto => {
    setErro('')
    try { setD(await api.detalhe(proto)) } catch (e) { setD(null); setErro(e.message) }
  }
  useEffect(() => { if (protocoloInicial) buscar(protocoloInicial) }, [protocoloInicial])

  const idx = d ? (d.status === 'ESCALADA' ? 1 : PASSOS.indexOf(d.status)) : -1

  return (
    <section className="cartao">
      <h1>Acompanhar solicitação</h1>
      <form className="linha" onSubmit={e => { e.preventDefault(); buscar(p) }}>
        <input value={p} onChange={e => setP(e.target.value)} placeholder="ZC-20261105-XXXXX" aria-label="Protocolo" />
        <button className="primario">Buscar</button>
      </form>
      {erro && <p className="erro">{erro}</p>}
      {d && (
        <>
          <ol className="passos">
            {PASSOS.map((s, i) => <li key={s} className={i <= idx ? 'feito' : ''}>{NOMES[s]}</li>)}
          </ol>
          {d.status === 'ESCALADA' && <p className="aviso">O prazo venceu e o caso foi escalado automaticamente para a gestão.</p>}
          <div className="grade2">
            <div>
              <p><b>{CATEGORIAS[d.categoria]}</b> · <span className={`selo ${d.prioridade_nivel.slice(0, 2)}`}>{d.prioridade_nivel}</span></p>
              <p className="sutil">Órgão: {d.orgao}</p>
              <p className="sutil">Aberto em {fmtData(d.criado_em)} · prazo {fmtData(d.prazo)}</p>
              {d.n_relatos_grupo > 1 && <p className="sutil">{d.n_relatos_grupo} relatos agrupados nesta ocorrência</p>}
              <blockquote>{d.texto_publico}</blockquote>
            </div>
            {d.imagem_path && <img className="foto" src={api.imagemUrl(d.protocolo)} alt="Foto enviada (anonimizada)" />}
          </div>
          <h3>Histórico (auditoria)</h3>
          <ul className="historico">
            {d.historico.map((h, i) => <li key={i}><time>{fmtData(h.ts)}</time> {h.acao.replace('STATUS_', '→ ')} <span className="sutil">por {h.ator}</span></li>)}
          </ul>
        </>
      )}
    </section>
  )
}
