import { useCallback, useEffect, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from 'recharts'
import { api, CATEGORIAS, STATUS, fmtData } from '../api.js'

const COR_PRIO = { P1: '#c62828', P2: '#ef6c00', P3: '#f9a825', P4: '#2e7d32' }
const COR_SENSOR = ['#1565c0', '#6a1b9a', '#00838f']

function Kpi({ titulo, valor, sufixo = '', destaque }) {
  return (
    <div className={`kpi ${destaque || ''}`}>
      <span>{titulo}</span>
      <strong>{valor ?? '—'}{valor != null && sufixo}</strong>
    </div>
  )
}

export default function Painel() {
  const [ind, setInd] = useState(null)
  const [lista, setLista] = useState([])
  const [sensores, setSensores] = useState([])
  const [filtro, setFiltro] = useState('abertas')

  const carregar = useCallback(async () => {
    const [i, l, s] = await Promise.all([api.indicadores(), api.listar(), api.sensores()])
    setInd(i); setLista(l); setSensores(s)
  }, [])

  useEffect(() => {
    carregar()
    const t = setInterval(carregar, 2000) // atualização "ao vivo" dos sensores
    return () => clearInterval(t)
  }, [carregar])

  const mudar = async (p, body) => { await api.atualizar(p, { ator: 'gestor', ...body }); carregar() }

  if (!ind) return <p className="cartao">Carregando painel…</p>

  const dadosCat = Object.entries(ind.por_categoria).map(([nome, qtd]) => ({ nome, qtd }))
  const dadosPrio = Object.entries(ind.por_prioridade).map(([nome, qtd]) => ({ nome, qtd }))
  const pontos = lista.filter(s => s.status !== 'CONCLUIDA')
  const visiveis = lista.filter(s => filtro === 'todas' || (filtro === 'abertas' ? s.status !== 'CONCLUIDA' : s.origem === 'sensor_iot')).slice(0, 15)

  // série de sensores alinhada por índice
  const serie = []
  sensores.forEach(sen => sen.serie.forEach((l, i) => {
    serie[i] = serie[i] || { t: l.ts.slice(11, 16) }
    serie[i][sen.sensor_id] = l.nivel_cm
  }))

  return (
    <div className="painel">
      <div className="kpis">
        <Kpi titulo="Solicitações" valor={ind.total} />
        <Kpi titulo="Abertas" valor={ind.abertas} />
        <Kpi titulo="Atrasadas (SLA)" valor={ind.atrasadas} destaque={ind.atrasadas ? 'alerta' : ''} />
        <Kpi titulo="Concluídas no prazo" valor={ind.pct_concluidas_no_prazo} sufixo="%" />
        <Kpi titulo="Tempo médio de resolução" valor={ind.tempo_medio_resolucao_h} sufixo=" h" />
        <Kpi titulo="Relatos agrupados (duplicados)" valor={ind.relatos_agrupados_pct} sufixo="%" />
        <Kpi titulo="Alertas de sensores" valor={ind.alertas_iot} destaque={ind.alertas_iot ? 'alerta' : ''} />
        <Kpi titulo="Textos com dados pessoais ocultados" valor={ind.pii_mascarada} />
      </div>

      <div className="grade2">
        <section className="cartao">
          <h3>Solicitações por tipo</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={dadosCat} layout="vertical" margin={{ left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" allowDecimals={false} />
              <YAxis type="category" dataKey="nome" width={150} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="qtd" name="Solicitações" fill="#0b5cab" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </section>
        <section className="cartao">
          <h3>Por prioridade</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={dadosPrio}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="nome" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="qtd" name="Solicitações" radius={[4, 4, 0, 0]}>
                {dadosPrio.map(d => <Cell key={d.nome} fill={COR_PRIO[d.nome.slice(0, 2)]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </section>
      </div>

      <div className="grade2">
        <section className="cartao">
          <h3>Mapa de ocorrências abertas</h3>
          <p className="sutil mini">Cada ponto é uma solicitação (cor = prioridade). Coordenadas de demonstração.</p>
          <ResponsiveContainer width="100%" height={280}>
            <ScatterChart margin={{ top: 10, right: 10, bottom: 10, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" dataKey="lng" name="Longitude" domain={['auto', 'auto']} tick={{ fontSize: 10 }} tickFormatter={v => v.toFixed(2)} />
              <YAxis type="number" dataKey="lat" name="Latitude" domain={['auto', 'auto']} tick={{ fontSize: 10 }} tickFormatter={v => v.toFixed(2)} />
              <ZAxis range={[40, 40]} />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} formatter={v => Number(v).toFixed(4)} />
              {['P1', 'P2', 'P3', 'P4'].map(p => (
                <Scatter key={p} name={p} data={pontos.filter(s => s.prioridade_nivel.startsWith(p))} fill={COR_PRIO[p]} />
              ))}
              <Legend />
            </ScatterChart>
          </ResponsiveContainer>
        </section>
        <section className="cartao">
          <h3>Sensores de bueiro (IoT · MQTT)</h3>
          <p className="sutil mini">Nível de água em cm, atualizado a cada 2 s. Linha vermelha = nível crítico. Dados simulados.</p>
          {sensores.length === 0 ? <p className="sutil">Nenhuma leitura ainda — rode o simulador e a ponte MQTT.</p> : (
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={serie}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="t" tick={{ fontSize: 10 }} minTickGap={20} />
                <YAxis domain={[0, 'dataMax + 5']} />
                <Tooltip />
                <Legend />
                <ReferenceLine y={30} stroke="#c62828" strokeDasharray="4 4" />
                {sensores.map((s, i) => <Line key={s.sensor_id} dataKey={s.sensor_id} stroke={COR_SENSOR[i % 3]} dot={false} strokeWidth={2} />)}
              </LineChart>
            </ResponsiveContainer>
          )}
        </section>
      </div>

      <section className="cartao">
        <div className="linha entre">
          <h3>Fila de atendimento (ordenada por prioridade)</h3>
          <select value={filtro} onChange={e => setFiltro(e.target.value)} aria-label="Filtro">
            <option value="abertas">Abertas</option>
            <option value="iot">Geradas por sensores</option>
            <option value="todas">Todas</option>
          </select>
        </div>
        <div className="tabela-rolagem">
          <table>
            <thead>
              <tr><th>Protocolo</th><th>Prioridade</th><th>Tipo (IA)</th><th>Bairro</th><th>Relato</th><th>Prazo</th><th>Status</th></tr>
            </thead>
            <tbody>
              {visiveis.map(s => (
                <tr key={s.protocolo}>
                  <td className="mono">{s.protocolo}{s.origem === 'sensor_iot' && <span className="tag-iot">IoT</span>}</td>
                  <td><span className={`selo ${s.prioridade_nivel.slice(0, 2)}`}>{s.prioridade_nivel.slice(0, 2)}</span> {s.prioridade_escore}</td>
                  <td>
                    <select value={s.categoria} onChange={e => mudar(s.protocolo, { status: s.status, categoria: e.target.value })} aria-label="Revisar categoria">
                      {Object.entries(CATEGORIAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </td>
                  <td>{s.bairro}</td>
                  <td className="relato">{s.texto_publico}</td>
                  <td className={new Date(s.prazo) < new Date() && s.status !== 'CONCLUIDA' ? 'atrasado' : ''}>{fmtData(s.prazo)}</td>
                  <td>
                    <select value={s.status} onChange={e => mudar(s.protocolo, { status: e.target.value })} aria-label="Status">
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
