import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { Alerta, Brilho, Camera, Escudo, Pin, Seta } from '../icons.jsx'

const BAIRROS = {
  'Centro': [-23.548, -46.636], 'Vila Esperança': [-23.5612, -46.6551], 'Jardim Primavera': [-23.575, -46.612],
  'Vila Mariana': [-23.589, -46.634], 'Jardim América': [-23.567, -46.668], 'Parque São Lucas': [-23.582, -46.551],
}

const EXEMPLOS = [
  'O bueiro da esquina está entupido e a água invade as casas quando chove. Tem criança passando!',
  'Poste apagado há duas semanas na frente da escola, à noite fica muito perigoso. Meu cel (11) 98765-4321',
  'Tem um buraco enorme no meio da pista, já estourou pneu de vários carros.',
]

const COMPONENTES = [
  ['categoria', 'Tipo de problema', 35], ['urgencia_texto', 'Urgência no texto', 25], ['severidade_foto', 'Gravidade na foto', 15],
  ['relatos_duplicados', 'Relatos parecidos', 15], ['iot_clima', 'Sensor e chuva', 20],
]

export function Prio({ nivel, curto }) {
  const p = (nivel || '').slice(0, 2)
  return <span className={`prio ${p}`}><span className="dot" />{curto ? p : nivel}</span>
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

  // prévia da IA enquanto o cidadão digita (debounce de 400 ms)
  useEffect(() => {
    clearTimeout(timer.current)
    if (texto.trim().length < 12) { setPrevia(null); return }
    timer.current = setTimeout(() => api.classificar(texto).then(setPrevia).catch(() => {}), 400)
    return () => clearTimeout(timer.current)
  }, [texto])

  const usarGPS = () => navigator.geolocation?.getCurrentPosition(
    p => { setCoord([p.coords.latitude, p.coords.longitude]); setBairro('') },
    () => setErro('Não conseguimos sua localização. Escolha o bairro na lista.'))

  const enviar = async e => {
    e.preventDefault()
    setErro(''); setEnviando(true)
    const fd = new FormData()
    fd.append('texto', texto); fd.append('lat', coord[0]); fd.append('lng', coord[1]); fd.append('bairro', bairro)
    if (contato && consent) { fd.append('contato', contato); fd.append('consentimento', 'true') }
    if (foto) fd.append('foto', foto)
    try { setRes(await api.criar(fd)); window.scrollTo({ top: 0 }) } catch (err) { setErro(err.message) } finally { setEnviando(false) }
  }

  if (res) {
    const c = res.prioridade.componentes
    return (
      <section className="resultado">
        <div className="card card-lg reveal">
          <p className="label">Protocolo</p>
          <h1 className="protocolo">{res.protocolo}</h1>
          <Prio nivel={res.prioridade.nivel} />
          <p className="resposta">{res.resposta}</p>
          <div className="grid-2">
            <div>
              <p className="label" style={{ marginBottom: 'var(--space-2)' }}>Como a IA decidiu</p>
              <ul className="lista-info">
                <li><span className="label">Categoria</span><b>{res.categoria_legivel} · {(res.confianca * 100).toFixed(0)}% de confiança</b></li>
                <li><span className="label">Encaminhado para</span><span>{res.prioridade.orgao}</span></li>
                {res.termos_urgencia.length > 0 && <li><span className="label">Sinais de urgência</span><span>{res.termos_urgencia.join(', ')}</span></li>}
                {res.visao && <li><span className="label">Foto analisada</span><span>{res.visao.area_danificada_pct}% de área danificada · {res.visao.n_regioes} região(ões) · nitidez {res.visao.qualidade_ok ? 'boa' : 'baixa'}{res.visao.rostos_anonimizados > 0 && ` · ${res.visao.rostos_anonimizados} rosto(s) desfocado(s)`}</span></li>}
              </ul>
              {res.pii_removida.length > 0 && <p className="aviso" style={{ marginTop: 'var(--space-3)' }}><Escudo /> Removemos do texto público: {res.pii_removida.join(', ')}</p>}
            </div>
            <div>
              <p className="label">Escore de prioridade</p>
              <p className="escore">{res.prioridade.escore}<small> / 100</small></p>
              <div style={{ marginTop: 'var(--space-2)' }}>
                {COMPONENTES.map(([k, rot, max]) => (
                  <div className="barra" key={k}>
                    <span className="muted">{rot}</span>
                    <span className="trilho"><i style={{ width: `${(c[k] / max) * 100}%` }} /></span>
                    <b>{c[k]}</b>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="acoes">
            <button className="btn btn-primary" onClick={() => irAcompanhar(res.protocolo)}>Acompanhar protocolo <Seta /></button>
            <button className="btn" onClick={() => { setRes(null); setTexto(''); setFoto(null) }}>Relatar outro problema</button>
          </div>
        </div>
      </section>
    )
  }

  return (
    <div className="hero">
      <section className="hero-texto reveal">
        <p className="label">Zeladoria urbana com IA</p>
        <h1 className="display">O que está acontecendo <em>na sua rua?</em></h1>
        <p className="lead">Escreva do seu jeito. A gente entende o problema, protege seus dados e encaminha para quem resolve.</p>
        <ol className="passos-ia">
          <li><span className="num">1</span><div><b>Você descreve</b><span>Texto livre e, se quiser, uma foto.</span></div></li>
          <li><span className="num">2</span><div><b>A IA organiza</b><span>Tipo, urgência, relatos parecidos e prioridade.</span></div></li>
          <li><span className="num">3</span><div><b>O órgão certo recebe</b><span>Com protocolo e prazo para você acompanhar.</span></div></li>
        </ol>
      </section>

      <form className="card card-lg reveal reveal-1" onSubmit={enviar}>
        <label className="field">
          <span>Descreva o problema</span>
          <textarea id="texto" className="textarea" rows={5} value={texto} onChange={e => setTexto(e.target.value)} required minLength={10}
            placeholder="Ex.: o bueiro da esquina está entupido e a rua alaga quando chove…" />
        </label>
        <div className="exemplos">
          {EXEMPLOS.map((ex, i) => <button type="button" className="chip" key={i} onClick={() => setTexto(ex)}>Exemplo {i + 1}</button>)}
        </div>

        {previa && (
          <div className="previa" aria-live="polite">
            <span className="ai-mark"><Brilho /></span>
            <span>IA entendeu: <b>{previa.categoria_legivel}</b> · {(previa.confianca * 100).toFixed(0)}%</span>
            {previa.urgencia > 0 && <span className="sinal"><Alerta /> urgência {(previa.urgencia * 100).toFixed(0)}%</span>}
            {previa.pii_detectada.length > 0 && <span className="sinal"><Escudo /> vamos ocultar: {previa.pii_detectada.join(', ')}</span>}
          </div>
        )}

        <div className="grid-2" style={{ marginTop: 'var(--space-3)' }}>
          <label className="field">
            <span>Bairro</span>
            <select id="bairro" className="select" value={bairro} onChange={e => { setBairro(e.target.value); setCoord(BAIRROS[e.target.value]) }}>
              {Object.keys(BAIRROS).map(b => <option key={b}>{b}</option>)}
              {!bairro && <option value="">Minha localização (GPS)</option>}
            </select>
            <button type="button" className="btn btn-ghost" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={usarGPS}><Pin /> Usar minha localização</button>
          </label>
          <div className="field">
            <span>Foto (opcional)</span>
            <label className="file">
              <Camera />
              <span className="muted" style={{ fontSize: 'var(--fs-btn)' }}>{foto ? foto.name : 'Escolher ou tirar uma foto'}</span>
              <input id="foto" type="file" accept="image/*" capture="environment" onChange={e => setFoto(e.target.files[0] || null)} />
            </label>
            <p className="nota">Rostos são desfocados e a localização do arquivo é apagada.</p>
          </div>
        </div>

        <label className="field" style={{ marginTop: 'var(--space-3)' }}>
          <span>Quer receber atualizações? (opcional)</span>
          <input id="contato" className="input" type="text" value={contato} onChange={e => setContato(e.target.value)} placeholder="E-mail ou WhatsApp" />
        </label>
        <label className="check">
          <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
          Autorizo o uso do contato só para avisos sobre este protocolo. Ele é apagado 90 dias depois do prazo.
        </label>

        {erro && <p className="erro" role="alert">{erro}</p>}
        <div className="form-acoes">
          <button className="btn btn-primary btn-block" disabled={enviando || texto.trim().length < 10}>
            {enviando ? 'Analisando…' : <>Enviar relato <Seta /></>}
          </button>
        </div>
      </form>
    </div>
  )
}
