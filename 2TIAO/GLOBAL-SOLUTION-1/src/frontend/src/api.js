// Cliente da API REST do ZelaCidade
const BASE = import.meta.env.VITE_API_URL || ''

async function req(caminho, opcoes = {}) {
  const r = await fetch(BASE + caminho, opcoes)
  const corpo = await r.json().catch(() => ({}))
  if (!r.ok) {
    const det = corpo.detail
    throw new Error(Array.isArray(det) ? det.map(d => d.msg || d).join(' ') : det || `Erro ${r.status}`)
  }
  return corpo
}

export const api = {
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
