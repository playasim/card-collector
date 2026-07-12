const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api';

export class ApiError extends Error {
  constructor(message, status, details) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.details = details;
  }
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      body?.error?.message ?? body?.detail ?? '请求失败，请稍后重试',
      response.status,
      body?.error?.details,
    );
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  dashboard: (range) => request(`/dashboard?range=${encodeURIComponent(range)}`),
  collections: () => request('/collections'),
  cards: ({ limit = 20, afterId, search } = {}) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (afterId) params.set('after_id', String(afterId));
    if (search) params.set('search', search);
    return request(`/cards?${params}`);
  },
  createCard: (payload) => request('/cards', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
};
