// Cliente da API REST do ZelaCidade
const BASE = import.meta.env.VITE_API_URL || ''

// Token do gestor: fica só nesta aba (sessionStorage) e expira em 8 h no servidor
const CHAVE = 'zela_token'
export const sessao = {
  get: () => { try { return sessionStorage.getItem(CHAVE) } catch { return null } },
  set: t => { try { t ? sessionStorage.setItem(CHAVE, t) : sessionStorage.removeItem(CHAVE) } catch { /* sem storage */ } },
}

async function req(caminho, opcoes = {}) {
  const tok = sessao.get()
  if (tok) opcoes = { ...opcoes, headers: { ...(opcoes.headers || {}), Authorization: `Bearer ${tok}` } }
  const r = await fetch(BASE + caminho, opcoes)
  if (r.status === 401 && tok) { sessao.set(null); window.dispatchEvent(new Event('zela:sessao-expirada')) }
  const corpo = await r.json().catch(() => ({}))
  if (!r.ok) {
    const det = corpo.detail
    throw new Error(Array.isArray(det) ? det.map(d => d.msg || d).join(' ') : det || `Erro ${r.status}`)
  }
  return corpo
}

export const api = {
  login: (usuario, senha) => req('/api/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ usuario, senha }),
  }),
  classificar: texto => req('/api/classificar', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ texto }),
  }),
  criar: formData => req('/api/solicitacoes', { method: 'POST', body: formData }),
  detalhe: protocolo => req(`/api/solicitacoes/${encodeURIComponent(protocolo.trim())}`),
  listar: (params = {}) => req('/api/solicitacoes?' + new URLSearchParams(params)),
  atualizar: (protocolo, body) => req(`/api/solicitacoes/${protocolo}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }),
  indicadores: () => req('/api/indicadores'),
  sensores: () => req('/api/sensores?janela=72'),
  transparencia: () => req('/api/transparencia'),
  auditoria: () => req('/api/auditoria?limite=30'),
  imagemUrl: p => `${BASE}/api/solicitacoes/${p}/imagem`,
}

export const CATEGORIAS = {
  buraco_via: 'Buraco / pavimentação',
  iluminacao: 'Iluminação pública',
  lixo_entulho: 'Lixo e entulho',
  arvore_poda: 'Árvore / poda',
  alagamento_bueiro: 'Alagamento / bueiro',
  calcada_acessibilidade: 'Calçada / acessibilidade',
  sinalizacao_semaforo: 'Sinalização / semáforo',
}

export const STATUS = ['RECEBIDA', 'ENCAMINHADA', 'EM_EXECUCAO', 'CONCLUIDA', 'ESCALADA']

export const fmtData = iso => iso ? new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }) : '—'
