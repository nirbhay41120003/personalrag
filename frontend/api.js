import axios from 'axios';

// Point this at your Cloudflare Tunnel URL (or localhost for dev)
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Simple session ID (persisted in sessionStorage so refreshes keep history)
const SESSION_ID =
  sessionStorage.getItem('rag_session') ||
  (() => {
    const id = crypto.randomUUID();
    sessionStorage.setItem('rag_session', id);
    return id;
  })();

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

/**
 * Chat with RAG (includes session_id for conversation memory).
 */
export const chatWithRAG = async (query, useRag = true, topK = 5) => {
  const response = await api.post('/chat', {
    query,
    use_rag: useRag,
    top_k: topK,
    session_id: SESSION_ID,
  });
  return response.data;
};

/**
 * Retrieve context only (no LLM call).
 */
export const retrieveContext = async (query, topK = 5) => {
  const response = await api.post('/retrieve', {
    query,
    use_rag: true,
    top_k: topK,
  });
  return response.data;
};

/**
 * Clear server-side conversation memory.
 */
export const clearHistory = async () => {
  const response = await api.post(`/clear-history?session_id=${SESSION_ID}`);
  return response.data;
};

/**
 * Health check.
 */
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
