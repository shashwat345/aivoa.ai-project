import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL });

export const listHcps = (search) => api.get("/api/hcps", { params: { search } }).then((r) => r.data);
export const createHcp = (data) => api.post("/api/hcps", data).then((r) => r.data);

export const createInteraction = (data) => api.post("/api/interactions", data).then((r) => r.data);
export const updateInteraction = (id, data) => api.patch(`/api/interactions/${id}`, data).then((r) => r.data);
export const listInteractions = (hcpId) =>
  api.get("/api/interactions", { params: { hcp_id: hcpId } }).then((r) => r.data);

export const sendChatMessage = (payload) => api.post("/api/chat", payload).then((r) => r.data);
