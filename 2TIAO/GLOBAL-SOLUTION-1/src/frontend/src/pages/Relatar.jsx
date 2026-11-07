import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

const BAIRROS = {
  'Centro': [-23.548, -46.636], 'Vila Esperança': [-23.5612, -46.6551], 'Jardim Primavera': [-23.575, -46.612],
  'Vila Mariana': [-23.589, -46.634], 'Jardim América': [-23.567, -46.668], 'Parque São Lucas': [-23.582, -46.551],
}

const EXEMPLOS = [
  'O bueiro da esquina está entupido e a água invade as casas quando chove. Tem criança passando!',
  'Poste apagado há duas semanas na frente da escola, à noite fica muito perigoso. Meu cel (11) 98765-4321',
  'Tem um buraco enorme no meio da pista, já estourou pneu de vários carros.',
]

function Barra({ rotulo, valor, max }) {
  return (
    <div className="barra">
      <span>{rotulo}</span>
      <div className="trilho"><div style={{ width: `${(valor / max) * 100}%` }} /></div>
      <b>{valor}</b>
    </div>
  )
}

export default function Relatar({ irAcompanhar }) {
  const [texto, setTexto] = useState('')
  const [bairro, setBairro] = useState('Vila Esperança')
  const [coord, setCoord] = useState(BAIRROS['Vila Esperança'])
  const [foto, setFoto] = useState(null)
  const [contato, setContato] = useState('')
  const [consent, setConsent] = useState(false)
  const [previa, setPrevia] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')
  const [res, setRes] = useState(null)
  const timer = useRef()

  // prévia da IA enquanto o cidadão digita (debounce 400 ms)
  useEffect(() => {
    clearTimeout(timer.current)
    if (texto.trim().length < 12) { setPrevia(null); return }
    timer.current = setTimeout(() => api.classificar(texto).then(setPrevia).catch(() => {}), 400)
    return () => clearTimeout(timer.current)
  }, [texto])

  const usarGPS = () => navigator.geolocation?.getCurrentPosition(
    p => { setCoord([p.coords.latitude, p.coords.longitude]); setBairro('') },
    () => setErro('Não foi possível obter sua localização — escolha o bairro.'))

  const enviar = async e => {
    e.preventDefault()
    setErro(''); setEnviando(true)
    const fd = new FormData()
    fd.append('texto', texto); fd.append('lat', coord[0]); fd.append('lng', coord[1]); fd.append('bairro', bairro)
    if (contato && consent) { fd.append('contato', contato); fd.append('consentimento', 'true') }
    if (foto) fd.append('foto', foto)
    try { setRes(await api.criar(fd)) } catch (err) { setErro(err.message) } finally { setEnviando(false) }
  }

  if (res) {
    const c = res.prioridade.componentes
    return (
      <section className="cartao resultado">
        <p className="rotulo">Protocolo</p>
        <h2 className="protocolo">{res.protocolo}</h2>
        <div className={`selo ${res.prioridade.nivel.slice(0, 2)}`}>{res.prioridade.nivel}</div>
        <p className="mensagem">{res.resposta}</p>
        <div className="grade2">
          <div>
            <h3>Como a IA decidiu</h3>
            <p><b>{res.categoria_legivel}</b> · confiança {(res.confianca * 100).toFixed(0)}%</p>
            <p className="sutil">Encaminhado para: {res.prioridade.orgao}</p>
            {res.termos_urgencia.length > 0 && <p className="sutil">Sinais de urgência: {res.termos_urgencia.join(', ')}</p>}
            {res.pii_removida.length > 0 && <p className="aviso">Por segurança removemos do texto público: {res.pii_removida.join(', ')}</p>}
          </div>
          <div>
            <h3>Escore de prioridade: {res.prioridade.escore}/100</h3>
            <Barra rotulo="Tipo de problema" valor={c.categoria} max={35} />
            <Barra rotulo="Urgência no texto" valor={c.urgencia_texto} max={25} />
            <Barra rotulo="Gravidade na foto" valor={c.severidade_foto} max={15} />
            <Barra rotulo="Relatos parecidos" valor={c.relatos_duplicados} max={15} />
            <Barra rotulo="Sensor / chuva" valor={c.iot_clima} max={20} />
          </div>
        </div>
        {res.visao && (
          <p className="sutil">Foto analisada: {res.visao.area_danificada_pct}% de área danificada,
            {' '}{res.visao.n_regioes} região(ões), nitidez {res.visao.qualidade_ok ? 'boa' : 'baixa — envie outra se puder'}
            {res.visao.rostos_anonimizados > 0 && `, ${res.visao.rostos_anonimizados} rosto(s) desfocado(s)`}.</p>
        )}
        <div className="acoes">
          <button className="primario" onClick={() => irAcompanhar(res.protocolo)}>Acompanhar este protocolo</button>
          <button onClick={() => { setRes(null); setTexto(''); setFoto(null) }}>Relatar outro problema</button>
        </div>
      </section>
    )
  }

  return (
    <form className="cartao" onSubmit={enviar}>
      <h1>O que está acontecendo na sua rua?</h1>
      <p className="sutil">Escreva do seu jeito. A inteligência artificial identifica o problema, o órgão responsável e a prioridade.</p>

      <label htmlFor="texto">Descreva o problema</label>
      <textarea id="texto" rows={5} value={texto} onChange={e => setTexto(e.target.value)} required minLength={10}
        placeholder="Ex.: o bueiro está entupido e a rua alaga quando chove…" />
      <div className="exemplos">
        {EXEMPLOS.map((ex, i) => <button type="button" key={i} onClick={() => setTexto(ex)}>Exemplo {i + 1}</button>)}
      </div>

      {previa && (
        <div className="previa" aria-live="polite">
          <span>IA entendeu: <b>{previa.categoria_legivel}</b> ({(previa.confianca * 100).toFixed(0)}%)</span>
          {previa.urgencia > 0 && <span className="tag-urg">urgência {(previa.urgencia * 100).toFixed(0)}%</span>}
          {previa.pii_detectada.length > 0 && <span className="tag-pii">dados pessoais serão ocultados: {previa.pii_detectada.join(', ')}</span>}
        </div>
      )}

      <div className="grade2">
        <div>
          <label htmlFor="bairro">Bairro</label>
          <select id="bairro" value={bairro} onChange={e => { setBairro(e.target.value); setCoord(BAIRROS[e.target.value]) }}>
            {Object.keys(BAIRROS).map(b => <option key={b}>{b}</option>)}
            {!bairro && <option value="">(localização do GPS)</option>}
          </select>
          <button type="button" className="link" onClick={usarGPS}>Usar minha localização</button>
          <p className="sutil mini">{coord[0].toFixed(4)}, {coord[1].toFixed(4)}</p>
        </div>
        <div>
          <label htmlFor="foto">Foto (opcional)</label>
          <input id="foto" type="file" accept="image/*" capture="environment" onChange={e => setFoto(e.target.files[0] || null)} />
          <p className="sutil mini">Rostos são desfocados e a localização do arquivo é apagada.</p>
        </div>
      </div>

      <label htmlFor="contato">Quer receber atualizações? (opcional)</label>
      <input id="contato" type="text" value={contato} onChange={e => setContato(e.target.value)} placeholder="e-mail ou WhatsApp" />
      <label className="check">
        <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
        Autorizo o uso do contato só para avisos sobre este protocolo. Ele é apagado 90 dias após o prazo.
      </label>

      {erro && <p className="erro" role="alert">{erro}</p>}
      <button className="primario grande" disabled={enviando || texto.trim().length < 10}>
        {enviando ? 'Analisando…' : 'Enviar relato'}
      </button>
    </form>
  )
}
