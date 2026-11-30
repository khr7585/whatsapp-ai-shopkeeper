import { createContext, useContext, useState } from "react";
import API from "../services/api";
const AuthContext = createContext();
export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(localStorage.getItem("access_token"));
  const login = async (email, password) => {
    const response = await API.post("/auth/login", {
      email,
      password,
    });
    const accessToken = response.data.access_token;
    localStorage.setItem("access_token", accessToken);
    setToken(accessToken);
    return response.data;
  };
  const logout = () => {
    localStorage.removeItem("access_token");
    setToken(null);
  };
  return (
    <AuthContext.Provider value={{ token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};
export const useAuth = () => useContext(AuthContext);