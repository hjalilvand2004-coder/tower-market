/** وضعیت احراز هویت و عضویت — منبع واحد برای نقش فعال و بازار انتخابی */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, getActiveMarketId, getTokens, setActiveMarketId, setTokens } from '../api/client'
import type { Membership, RoleInfo, User } from '../api/types'

interface AuthState {
  user: User | null
  roles: RoleInfo[]
  memberships: Membership[]
  loading: boolean
  activeMarketId: number | null
  activeMarket: Membership | null
  login: (phone: string, code: string, adminPin?: string) => Promise<void>
  logout: () => void
  refresh: () => Promise<void>
  selectMarket: (id: number | null) => void
  rolesForMarket: (marketId: number | null) => string[]
}

const Ctx = createContext<AuthState>(null as unknown as AuthState)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [roles, setRoles] = useState<RoleInfo[]>([])
  const [memberships, setMemberships] = useState<Membership[]>([])
  const [loading, setLoading] = useState<boolean>(!!getTokens())
  const [activeMarketId, setActive] = useState<number | null>(getActiveMarketId())

  const loadData = useCallback(async () => {
    if (!getTokens()) {
      setUser(null)
      setRoles([])
      setMemberships([])
      return
    }
    setLoading(true)
    try {
      const me = await api<{ user: User; roles: RoleInfo[] }>('/me')
      setUser(me.user)
      setRoles(me.roles)
      const ms = await api<{ items: Membership[] }>('/me/memberships')
      setMemberships(ms.items)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const login = useCallback(async (phone: string, code: string, adminPin?: string) => {
    const data = await api<{ user: User; roles: RoleInfo[]; access_token: string; refresh_token: string }>(
      '/auth/otp/verify',
      { body: { phone, code, admin_pin: adminPin } },
    )
    setTokens({ access_token: data.access_token, refresh_token: data.refresh_token })
    setUser(data.user)
    setRoles(data.roles)
    await loadData()
  }, [loadData])

  const logout = useCallback(() => {
    setTokens(null)
    setUser(null)
    setRoles([])
    setMemberships([])
    setActiveMarketId(null)
    setActive(null)
  }, [])

  const selectMarket = useCallback((id: number | null) => {
    setActiveMarketId(id)
    setActive(id)
  }, [])

  const activeMarket = useMemo(
    () => memberships.find((m) => m.market_id === activeMarketId && m.status === 'active') ?? null,
    [memberships, activeMarketId],
  )

  const rolesForMarket = useCallback(
    (marketId: number | null) => {
      const list = roles.filter((r) => r.market_id === marketId).map((r) => r.role)
      if (marketId && memberships.some((m) => m.market_id === marketId && m.status === 'active')
        && !list.includes('buyer')) list.push('buyer')
      if (user?.is_super_admin && !list.includes('market_admin')) list.push('market_admin')
      return list
    },
    [roles, memberships, user],
  )

  return (
    <Ctx.Provider value={{
      user, roles, memberships, loading, activeMarketId, activeMarket,
      login, logout, refresh: loadData, selectMarket, rolesForMarket,
    }}>
      {children}
    </Ctx.Provider>
  )
}

export function useAuth() {
  return useContext(Ctx)
}
