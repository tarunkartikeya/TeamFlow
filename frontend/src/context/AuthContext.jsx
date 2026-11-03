import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../services/api';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('teamflow_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [organizations, setOrganizations] = useState(() => {
    const saved = localStorage.getItem('teamflow_orgs');
    return saved ? JSON.parse(saved) : [];
  });
  const [activeOrg, setActiveOrg] = useState(() => {
    const saved = localStorage.getItem('teamflow_active_org');
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('teamflow_access');
    if (token) {
      api.get('/auth/profile/')
        .then((res) => {
          setUser(res.data);
          localStorage.setItem('teamflow_user', JSON.stringify(res.data));
        })
        .catch(() => {
          logout();
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email, password) => {
    const response = await api.post('/auth/login/', { email, password });
    const { access, refresh, user, organizations, active_organization } = response.data;
    
    localStorage.setItem('teamflow_access', access);
    localStorage.setItem('teamflow_refresh', refresh);
    localStorage.setItem('teamflow_user', JSON.stringify(user));
    localStorage.setItem('teamflow_orgs', JSON.stringify(organizations || []));
    if (active_organization) {
      localStorage.setItem('teamflow_active_org', JSON.stringify(active_organization));
    }

    setUser(user);
    setOrganizations(organizations || []);
    setActiveOrg(active_organization || null);
    return response.data;
  };

  const register = async (userData) => {
    const response = await api.post('/auth/register/', userData);
    const { access, refresh, user, organizations, active_organization } = response.data;
    
    localStorage.setItem('teamflow_access', access);
    localStorage.setItem('teamflow_refresh', refresh);
    localStorage.setItem('teamflow_user', JSON.stringify(user));
    localStorage.setItem('teamflow_orgs', JSON.stringify(organizations || []));
    if (active_organization) {
      localStorage.setItem('teamflow_active_org', JSON.stringify(active_organization));
    }
    
    setUser(user);
    setOrganizations(organizations || []);
    setActiveOrg(active_organization || null);
    return response.data;
  };

  const switchOrganization = (org) => {
    setActiveOrg(org);
    localStorage.setItem('teamflow_active_org', JSON.stringify(org));
    window.location.reload();
  };

  const logout = () => {
    const refresh = localStorage.getItem('teamflow_refresh');
    if (refresh) {
      api.post('/auth/logout/', { refresh }).catch(() => {});
    }
    localStorage.clear();
    setUser(null);
    setOrganizations([]);
    setActiveOrg(null);
    window.location.href = '/login';
  };

  return (
    <AuthContext.Provider value={{
      user,
      organizations,
      activeOrg,
      loading,
      login,
      register,
      logout,
      switchOrganization,
      isSuperAdmin: Boolean(user?.is_superadmin),
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
