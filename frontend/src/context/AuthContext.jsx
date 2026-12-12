// import { createContext, useContext, useState } from "react";
// import API from "../services/api";

// const AuthContext = createContext(null);

// export const AuthProvider = ({ children }) => {
//   const [token, setToken] = useState(() =>
//     localStorage.getItem("access_token"),
//   );

//   const login = async (email, password) => {
//     const response = await API.post("/auth/login", {
//       email,
//       password,
//     });

//     const accessToken = response.data.access_token;

//     if (!accessToken) {
//       throw new Error("Authentication token not received");
//     }

//     localStorage.setItem("access_token", accessToken);

//     setToken(accessToken);

//     return response.data;
//   };

//   const logout = () => {
//     localStorage.removeItem("access_token");
//     setToken(null);
//   };

//   return (
//     <AuthContext.Provider
//       value={{
//         token,
//         login,
//         logout,
//         isAuthenticated: Boolean(token),
//       }}
//     >
//       {children}
//     </AuthContext.Provider>
//   );
// };

// export const useAuth = () => {
//   const context = useContext(AuthContext);

//   if (!context) {
//     throw new Error("useAuth must be used inside AuthProvider");
//   }

//   return context;
// };

import {
  createContext,
  useContext,
  useState,
  useEffect,
} from "react";

import API from "../services/api";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() =>
    localStorage.getItem("access_token")
  );

  const [authLoading, setAuthLoading] = useState(true);

  // Validate saved token when application starts
  useEffect(() => {
    let mounted = true;

    // Automatically handle unauthorized API responses
    const interceptor = API.interceptors.response.use(
      (response) => response,
      (error) => {
        if (
          error.response?.status === 401 ||
          error.response?.status === 403
        ) {
          localStorage.removeItem("access_token");

          if (mounted) {
            setToken(null);
          }
        }

        return Promise.reject(error);
      }
    );

    const validateSession = async () => {
      const savedToken = localStorage.getItem("access_token");

      if (!savedToken) {
        if (mounted) {
          setToken(null);
          setAuthLoading(false);
        }
        return;
      }

      try {
        // Backend verifies whether JWT is valid
        await API.get("/auth/me");

        if (mounted) {
          setToken(savedToken);
        }
      } catch (error) {
        if (
          error.response?.status === 401 ||
          error.response?.status === 403
        ) {
          localStorage.removeItem("access_token");

          if (mounted) {
            setToken(null);
          }
        } else {
          // Keep session if backend is temporarily unavailable
          if (mounted) {
            setToken(savedToken);
          }
        }
      } finally {
        if (mounted) {
          setAuthLoading(false);
        }
      }
    };

    validateSession();

    return () => {
      mounted = false;
      API.interceptors.response.eject(interceptor);
    };
  }, []);

  // Login
  const login = async (email, password) => {
    const response = await API.post("/auth/login", {
      email,
      password,
    });

    const accessToken = response.data.access_token;

    if (!accessToken) {
      throw new Error("Authentication token not received");
    }

    localStorage.setItem("access_token", accessToken);

    setToken(accessToken);

    return response.data;
  };

  // Logout
  const logout = () => {
    localStorage.removeItem("access_token");
    setToken(null);
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        login,
        logout,
        authLoading,
        isAuthenticated: Boolean(token),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }

  return context;
};