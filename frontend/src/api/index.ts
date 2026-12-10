import client from './client'
import type {
  DamperRow,
  LoginResponse,
  Meta,
  ModeValues,
  Platform,
  PlatformTarget,
  Project,
  RawTarget,
  SubProject,
  TargetView,
  User,
} from './types'

export const authApi = {
  login: (username: string, password: string) =>
    client.post<LoginResponse>('/auth/login', { username, password }).then((r) => r.data),
  me: () => client.get<User>('/auth/me').then((r) => r.data),
}

export const metaApi = {
  get: () => client.get<Meta>('/meta').then((r) => r.data),
}

export interface PlatformPayload {
  name: string
  description?: string
  sort_order?: number
}

export const platformApi = {
  list: () => client.get<Platform[]>('/platforms').then((r) => r.data),
  create: (payload: PlatformPayload) =>
    client.post<Platform>('/platforms', payload).then((r) => r.data),
  update: (id: number, payload: Partial<PlatformPayload>) =>
    client.patch<Platform>(`/platforms/${id}`, payload).then((r) => r.data),
  remove: (id: number) =>
    client.delete<{ deleted: number; detached_projects: number }>(`/platforms/${id}`).then((r) => r.data),
  getTarget: (id: number) => client.get<PlatformTarget>(`/platforms/${id}/target`).then((r) => r.data),
  saveTarget: (
    id: number,
    payload: {
      cg_height: number | null
      modes: string[]
      objective: Record<string, ModeValues>
      component: Record<string, Record<string, number | null>>
    },
  ) => client.put(`/platforms/${id}/target`, payload).then((r) => r.data),
}

export interface ProjectPayload {
  name?: string
  description?: string
  platform_id?: number | null
  curb_mass?: number | null
  wheelbase?: number | null
}

export const projectApi = {
  list: () => client.get<Project[]>('/projects').then((r) => r.data),
  get: (id: number) => client.get<Project>(`/projects/${id}`).then((r) => r.data),
  create: (payload: ProjectPayload) => client.post<Project>('/projects', payload).then((r) => r.data),
  update: (id: number, payload: ProjectPayload) =>
    client.patch<Project>(`/projects/${id}`, payload).then((r) => r.data),
  remove: (id: number) => client.delete(`/projects/${id}`).then((r) => r.data),
  listSubs: (id: number) => client.get<SubProject[]>(`/projects/${id}/sub-projects`).then((r) => r.data),
  createSub: (id: number, payload: Partial<SubProject>) =>
    client.post<SubProject>(`/projects/${id}/sub-projects`, payload).then((r) => r.data),
}

export const subProjectApi = {
  update: (id: number, payload: Partial<SubProject>) =>
    client.patch<SubProject>(`/sub-projects/${id}`, payload).then((r) => r.data),
  remove: (id: number) => client.delete(`/sub-projects/${id}`).then((r) => r.data),
  targetView: (id: number) => client.get<TargetView>(`/sub-projects/${id}/target-view`).then((r) => r.data),
  rawTarget: (id: number) => client.get<RawTarget>(`/sub-projects/${id}/target`).then((r) => r.data),
  saveTarget: (
    id: number,
    payload: {
      cg_height: number | null
      modes: string[]
      competitors: { project_id: number; sub_project_id: number }[]
      objective: Record<string, ModeValues>
      component: Record<string, Record<string, number | null>>
      damper: DamperRow[]
    },
  ) => client.put(`/sub-projects/${id}/target`, payload).then((r) => r.data),
}
