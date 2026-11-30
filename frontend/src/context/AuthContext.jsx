import { createContext, useContext, useState } from "react";
import API from "../services/api";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() =>
    localStorage.getItem("access_token"),
  );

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
