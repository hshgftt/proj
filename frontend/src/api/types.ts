/** 与后端 schemas.py / services/target_view.py 一一对应的类型。 */

export interface User {
  id: number
  username: string
  display_name: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Platform {
  id: number
  name: string
  description: string
  sort_order: number
  project_count: number
}

export interface Project {
  id: number
  name: string
  description: string
  owner_id: number
  owner_name: string
  platform_id: number | null
  platform_name: string | null
  curb_mass: number | null
  wheelbase: number | null
  sub_project_count: number
  can_edit: boolean
  updated_at: string
}

export interface SubProject {
  id: number
  project_id: number
  name: string
  front_suspension: string
  rear_suspension: string
  n_node_date: string | null
  n_node_na: boolean
  b_node_date: string | null
  b_node_na: boolean
  sort_order: number
  has_target: boolean
}

export interface MetricDef {
  code: string
  name: string
  unit: string
  page_code: string
  sort_order: number
}

export interface Meta {
  modes: string[]
  objective_metrics: MetricDef[]
  component_metrics: MetricDef[]
  component_positions: string[]
}

/** {模式: 数值} */
export type ModeValues = Record<string, number | null>

export interface CompetitorCell {
  project_id: number
  sub_project_id: number
  project_name: string
  values: ModeValues
}

export interface ObjectiveRow {
  code: string
  name: string
  unit: string
  current: ModeValues
  platform: ModeValues
  competitors: CompetitorCell[]
}

export interface ComponentRow {
  code: string
  name: string
  unit: string
  current: Record<string, number | null>
  platform: Record<string, number | null>
}

export interface DamperRow {
  position: 'front' | 'rear'
  speed: number | null
  force: number | null
}

export interface CompetitorRef {
  project_id: number
  project_name: string
  sub_project_id: number
  sub_project_name: string
  modes: string[]
}

export interface TargetView {
  sub_project: {
    id: number
    name: string
    front_suspension: string
    rear_suspension: string
    n_node_date: string | null
    n_node_na: boolean
    b_node_date: string | null
    b_node_na: boolean
    has_target: boolean
  }
  project: {
    id: number
    name: string
    owner_id: number
    owner_name: string
    curb_mass: number | null
    wheelbase: number | null
    platform_id: number | null
    platform_name: string | null
    can_edit: boolean
  }
  cg_height: number | null
  modes: string[]
  editable_modes: string[]
  column_modes: string[]
  platform_target: {
    platform_id: number | null
    platform_name: string | null
    modes: string[]
    cg_height: number | null
  }
  competitors: CompetitorRef[]
  objective_rows: ObjectiveRow[]
  component_rows: ComponentRow[]
  damper: DamperRow[]
}

export interface PlatformTarget {
  platform_id: number
  platform_name: string
  cg_height: number | null
  modes: string[]
  column_modes: string[]
  objective: Record<string, ModeValues>
  component: Record<string, Record<string, number | null>>
  updated_at: string | null
}

export interface RawTarget {
  sub_project_id: number
  has_target: boolean
  cg_height: number | null
  modes: string[]
  competitors: { project_id: number; sub_project_id: number }[]
  objective: Record<string, ModeValues>
  component: Record<string, Record<string, number | null>>
  damper: DamperRow[]
  updated_at: string | null
}
