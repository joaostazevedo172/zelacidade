import { useEffect, useState } from 'react'
import { api, CATEGORIAS, fmtData } from '../api.js'
import { Alerta, Busca } from '../icons.jsx'
import { Prio } from './Relatar.jsx'

const PASSOS = ['RECEBIDA', 'ENCAMINHADA', 'EM_EXECUCAO', 'CONCLUIDA']
const NOMES = { RECEBIDA: 'Recebida', ENCAMINHADA: 'Encaminhada', EM_EXECUCAO: 'Em execução', CONCLUIDA: 'Concluída', ESCALADA: 'Escalada' }
const ACOES = { CRIADA: 'Solicitação criada', RECLASSIFICADA_HUMANO: 'Categoria revisada pelo gestor' }
const acao = a => ACOES[a] || (a.startsWith('STATUS_') ? 'Status: ' + (NOMES[a.slice(7)] || a.slice(7)) : a)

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
    <section style={{ maxWidth: 960, margin: '0 auto' }}>
      <div className="reveal">
        <p className="label">Acompanhamento</p>
        <h1 className="display" style={{ margin: 'var(--space-2) 0' }}>Onde está o seu <em>pedido?</em></h1>
        <p className="lead">Digite o protocolo que você recebeu para ver cada etapa e quem cuida dela.</p>
        <form className="busca" onSubmit={e => { e.preventDefault(); buscar(p) }}>
          <input className="input" value={p} onChange={e => setP(e.target.value)} placeholder="ZC-20261105-XXXXX" aria-label="Protocolo" />
          <button className="btn btn-primary"><Busca /> Buscar</button>
        </form>
        {erro && <p className="erro">{erro}</p>}
      </div>

      {d && (
        <div className="card card-lg reveal reveal-1" style={{ marginTop: 'var(--space-5)' }}>
          <div className="card-head">
            <span className="mono" style={{ fontSize: 'var(--fs-lead)', fontWeight: 600 }}>{d.protocolo}</span>
            <Prio nivel={d.prioridade_nivel} />
          </div>
          <ol className="stepper" aria-label="Etapas">
            {PASSOS.map((s, i) => <li key={s} className={i <= idx ? 'feito' : ''}>{NOMES[s]}</li>)}
          </ol>
          {d.status === 'ESCALADA' && <p className="aviso" style={{ marginBottom: 'var(--space-3)' }}><Alerta /> O prazo venceu e o caso foi escalado automaticamente para a gestão.</p>}
          <div className="grid-2">
            <div>
              <ul className="lista-info">
                <li><span className="label">Tipo</span><b>{CATEGORIAS[d.categoria]}</b></li>
                <li><span className="label">Órgão responsável</span><span>{d.orgao}</span></li>
                <li><span className="label">Aberto em · prazo</span><span>{fmtData(d.criado_em)} · {fmtData(d.prazo)}</span></li>
                {d.n_relatos_grupo > 1 && <li><span className="label">Ocorrência</span><span>{d.n_relatos_grupo} relatos agrupados</span></li>}
              </ul>
              <blockquote className="citacao">{d.texto_publico}</blockquote>
            </div>
            <div>
              {d.imagem_path
                ? <img className="foto" src={api.imagemUrl(d.protocolo)} alt="Foto enviada, já anonimizada" />
                : <div className="card-flat vazio">Sem foto neste relato</div>}
            </div>
          </div>
          <p className="label" style={{ margin: 'var(--space-4) 0 var(--space-2)' }}>Histórico · auditoria</p>
          <ul className="timeline historico">
            {d.historico.map((h, i) => <li key={i}><time>{fmtData(h.ts)}</time>{acao(h.acao)} <span className="muted">· {h.ator}</span></li>)}
          </ul>
        </div>
      )}
    </section>
  )
}
