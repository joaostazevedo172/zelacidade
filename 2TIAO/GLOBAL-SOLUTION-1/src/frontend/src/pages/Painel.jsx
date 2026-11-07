import { useCallback, useEffect, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ReferenceLine, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from 'recharts'
import { api, CATEGORIAS, STATUS, fmtData, sessao } from '../api.js'
import { Escudo, Seta } from '../icons.jsx'
import { Prio } from './Relatar.jsx'

// Cores lidas dos tokens do :root (uma única fonte de verdade)
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim()
const T = () => ({
  accent: css('--accent'), ink: css('--ink'), g1: css('--gray-1'), g2: css('--gray-2'), line: css('--line'),
  sunk: css('--surface-sunk'), P1: css('--p1'), P2: css('--p2'), P3: css('--p3'), P4: css('--p4'),
})
const SENSOR_TOK = ['--accent', '--ink', '--gray-2']
const eixo = t => ({ tick: { fontSize: 12, fill: t.g2 }, axisLine: { stroke: t.line }, tickLine: false })
const tooltip = { contentStyle: { borderRadius: 12, border: 'none', boxShadow: '0 8px 24px rgba(16,18,29,.10)', fontSize: 14 }, cursor: { fill: 'rgba(22,24,29,.03)' } }

function Kpi({ titulo, valor, sufixo, alerta }) {
  return (
    <div className={`kpi ${alerta ? 'alerta' : ''}`}>
      <span className="label">{titulo}</span>
      <strong>{valor ?? '—'}{valor != null && sufixo && <small>{sufixo}</small>}</strong>
    </div>
  )
}

function PainelConteudo({ sair }) {
  const [ind, setInd] = useState(null)
  const [lista, setLista] = useState([])
  const [sensores, setSensores] = useState([])
  const [filtro, setFiltro] = useState('abertas')
  const t = T()

  const carregar = useCallback(async () => {
    const [i, l, s] = await Promise.all([api.indicadores(), api.listar(), api.sensores()])
    setInd(i); setLista(l); setSensores(s)
  }, [])

  useEffect(() => {
    carregar()
    const id = setInterval(carregar, 2000) // atualização "ao vivo" dos sensores
    return () => clearInterval(id)
  }, [carregar])

  const mudar = async (p, body) => { await api.atualizar(p, { ator: 'gestor', ...body }); carregar() }

  if (!ind) return <div className="kpis">{[0, 1, 2, 3].map(i => <div key={i} className="esqueleto" />)}</div>

  const dadosCat = Object.entries(ind.por_categoria).map(([nome, qtd]) => ({ nome, qtd }))
  const dadosPrio = Object.entries(ind.por_prioridade).map(([nome, qtd]) => ({ nome: nome.slice(0, 2), qtd }))
  const pontos = lista.filter(s => s.status !== 'CONCLUIDA')
  const visiveis = lista.filter(s => filtro === 'todas' || (filtro === 'abertas' ? s.status !== 'CONCLUIDA' : s.origem === 'sensor_iot')).slice(0, 15)
  const serie = []
  sensores.forEach(sen => sen.serie.forEach((l, i) => {
    serie[i] = serie[i] || { t: l.ts.slice(11, 16) }
    serie[i][sen.sensor_id] = l.nivel_cm
  }))

  return (
    <div>
      <div className="painel-head reveal">
        <div>
          <p className="label">Painel do gestor</p>
          <h1 className="display" style={{ marginTop: 'var(--space-2)' }}>A cidade, <em>em tempo real.</em></h1>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <span className="ao-vivo"><span className="dot" /> Ao vivo · atualiza a cada 2 s</span>
          <button className="btn btn-ghost" onClick={sair}>Sair</button>
        </div>
      </div>

      <div className="kpis reveal reveal-1">
        <Kpi titulo="Solicitações" valor={ind.total} />
        <Kpi titulo="Abertas" valor={ind.abertas} />
        <Kpi titulo="Atrasadas (SLA)" valor={ind.atrasadas} alerta={ind.atrasadas > 0} />
        <Kpi titulo="Concluídas no prazo" valor={ind.pct_concluidas_no_prazo} sufixo="%" />
        <Kpi titulo="Tempo médio de resolução" valor={ind.tempo_medio_resolucao_h} sufixo="h" />
        <Kpi titulo="Relatos agrupados" valor={ind.relatos_agrupados_pct} sufixo="%" />
        <Kpi titulo="Alertas de sensores" valor={ind.alertas_iot} alerta={ind.alertas_iot > 0} />
        <Kpi titulo="Dados pessoais ocultados" valor={ind.pii_mascarada} />
      </div>

      <div className="paineis reveal reveal-2">
        <section className="card">
          <div className="card-head"><p className="label">Solicitações por tipo</p></div>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={dadosCat} layout="vertical" margin={{ left: 8, right: 16 }}>
              <CartesianGrid stroke={t.line} horizontal={false} />
              <XAxis type="number" allowDecimals={false} {...eixo(t)} />
              <YAxis type="category" dataKey="nome" width={168} {...eixo(t)} tick={{ fontSize: 12, fill: t.g1 }} />
              <Tooltip {...tooltip} />
              <Bar dataKey="qtd" name="Solicitações" fill={t.accent} radius={[0, 8, 8, 0]} barSize={16} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </section>
        <section className="card">
          <div className="card-head"><p className="label">Por prioridade</p></div>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={dadosPrio} margin={{ right: 8 }}>
              <CartesianGrid stroke={t.line} vertical={false} />
              <XAxis dataKey="nome" {...eixo(t)} />
              <YAxis allowDecimals={false} {...eixo(t)} />
              <Tooltip {...tooltip} />
              <Bar dataKey="qtd" name="Solicitações" radius={[8, 8, 0, 0]} barSize={48} isAnimationActive={false}>
                {dadosPrio.map(d => <Cell key={d.nome} fill={t[d.nome]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </section>
      </div>

      <div className="paineis reveal reveal-3">
        <section className="card">
          <div className="card-head"><p className="label">Mapa de ocorrências abertas</p><span className="subtle">coordenadas de demonstração</span></div>
          <ResponsiveContainer width="100%" height={280}>
            <ScatterChart margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid stroke={t.line} />
              <XAxis type="number" dataKey="lng" name="Longitude" domain={['auto', 'auto']} {...eixo(t)} tickFormatter={v => v.toFixed(2)} />
              <YAxis type="number" dataKey="lat" name="Latitude" domain={['auto', 'auto']} {...eixo(t)} tickFormatter={v => v.toFixed(2)} />
              <ZAxis range={[48, 48]} />
              <Tooltip {...tooltip} formatter={v => Number(v).toFixed(4)} />
              {['P1', 'P2', 'P3', 'P4'].map(p => (
                <Scatter key={p} name={p} data={pontos.filter(s => s.prioridade_nivel.startsWith(p))} fill={t[p]} fillOpacity={0.85} isAnimationActive={false} />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
          <div className="legenda">{['P1', 'P2', 'P3', 'P4'].map(p => <span key={p}><span className="dot" style={{ color: t[p] }} />{p}</span>)}</div>
        </section>
        <section className="card">
          <div className="card-head"><p className="label">Sensores de bueiro · IoT / MQTT</p><span className="subtle">nível em cm · simulado</span></div>
          {sensores.length === 0 ? <div className="card-flat vazio">Nenhuma leitura ainda. Rode o simulador e a ponte MQTT.</div> : (
            <>
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={serie} margin={{ right: 8 }}>
                  <CartesianGrid stroke={t.line} vertical={false} />
                  <XAxis dataKey="t" {...eixo(t)} minTickGap={24} />
                  <YAxis domain={[0, 'dataMax + 5']} {...eixo(t)} />
                  <Tooltip {...tooltip} />
                  <ReferenceLine y={30} stroke={t.P1} strokeDasharray="4 4" label={{ value: 'crítico 30 cm', position: 'insideTopRight', fill: t.P1, fontSize: 12 }} />
                  {sensores.map((s, i) => <Line key={s.sensor_id} dataKey={s.sensor_id} stroke={css(SENSOR_TOK[i % 3])} dot={false} strokeWidth={2} isAnimationActive={false} />)}
                </LineChart>
              </ResponsiveContainer>
              <div className="legenda">{sensores.map((s, i) => <span key={s.sensor_id}><span className="dot" style={{ color: css(SENSOR_TOK[i % 3]) }} />{s.sensor_id} · {s.bairro}</span>)}</div>
            </>
          )}
        </section>
      </div>

      <section className="card reveal reveal-4">
        <div className="card-head">
          <p className="label">Fila de atendimento · por prioridade</p>
          <select className="select filtro linha-filtro" value={filtro} onChange={e => setFiltro(e.target.value)} aria-label="Filtro da fila">
            <option value="abertas">Abertas</option>
            <option value="iot">Geradas por sensores</option>
            <option value="todas">Todas</option>
          </select>
        </div>
        <div className="tabela-wrap">
          <table>
            <thead>
              <tr><th>Protocolo</th><th>Prioridade</th><th>Tipo (IA)</th><th>Bairro</th><th>Relato</th><th>Prazo</th><th>Status</th></tr>
            </thead>
            <tbody>
              {visiveis.map(s => (
                <tr key={s.protocolo}>
                  <td className="mono">{s.protocolo}{s.origem === 'sensor_iot' && <><br /><span className="prio tag-iot" style={{ marginTop: 8 }}>IoT</span></>}</td>
                  <td><Prio nivel={s.prioridade_nivel} curto /> <span className="muted">{s.prioridade_escore}</span></td>
                  <td>
                    <select className="select" value={s.categoria} onChange={e => mudar(s.protocolo, { status: s.status, categoria: e.target.value })} aria-label="Revisar categoria">
                      {Object.entries(CATEGORIAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </td>
                  <td>{s.bairro}</td>
                  <td className="relato">{s.texto_publico}</td>
                  <td className={new Date(s.prazo) < new Date() && s.status !== 'CONCLUIDA' ? 'atrasado' : ''}>{fmtData(s.prazo)}</td>
                  <td>
                    <select className="select" value={s.status} onChange={e => mudar(s.protocolo, { status: e.target.value })} aria-label="Status">
                      {STATUS.map(x => <option key={x}>{x}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}


// Área restrita: o painel só abre com login do gestor (token assinado, 8 h)
function Login({ entrar }) {
  const [usuario, setUsuario] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const enviar = async e => {
    e.preventDefault(); setErro(''); setEnviando(true)
    try { const r = await api.login(usuario, senha); sessao.set(r.token); entrar() } catch (err) { setErro(err.message) } finally { setEnviando(false) }
  }
  return (
    <div className="login reveal">
      <p className="label">Área restrita</p>
      <h1 className="display" style={{ margin: 'var(--space-2) 0' }}>Painel do <em>gestor.</em></h1>
      <p className="lead">A fila completa, a revisão da IA e a troca de status ficam protegidas. O cidadão continua acompanhando o pedido só com o protocolo.</p>
      <form className="card card-lg" onSubmit={enviar} style={{ marginTop: 'var(--space-4)' }}>
        <label className="field"><span>Usuário</span>
          <input className="input" id="usuario" autoComplete="username" value={usuario} onChange={e => setUsuario(e.target.value)} required /></label>
        <label className="field"><span>Senha</span>
          <input className="input" id="senha" type="password" autoComplete="current-password" value={senha} onChange={e => setSenha(e.target.value)} required /></label>
        {erro && <p className="erro" role="alert">{erro}</p>}
        <div className="form-acoes"><button className="btn btn-primary btn-block" disabled={enviando}>{enviando ? 'Entrando…' : <>Entrar <Seta /></>}</button></div>
        <p className="nota" style={{ display: 'flex', gap: 'var(--space-1)', alignItems: 'center', marginTop: 'var(--space-2)' }}><Escudo /> Demonstração: usuário <b>gestor</b> · senha <b>zelacidade2026</b></p>
      </form>
    </div>
  )
}

export default function Painel() {
  const [logado, setLogado] = useState(() => Boolean(sessao.get()))
  useEffect(() => {
    const f = () => setLogado(false)
    window.addEventListener('zela:sessao-expirada', f)
    return () => window.removeEventListener('zela:sessao-expirada', f)
  }, [])
  if (!logado) return <Login entrar={() => setLogado(true)} />
  return <PainelConteudo sair={() => { sessao.set(null); setLogado(false) }} />
}
