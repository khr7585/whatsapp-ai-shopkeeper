import { useState } from "react";
import { Menu, Search, Bell, UserCircle } from "lucide-react";

import "./Navbar.css";

function Navbar({ onMenuClick }) {
  const [search, setSearch] = useState("");

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button
          className="menu-button"
          onClick={onMenuClick}
          aria-label="Open sidebar"
        >
          <Menu size={24} />
        </button>

        <h2>Shopkeeper Dashboard</h2>
      </div>

      <div className="navbar-right">
        <div className="navbar-search">
          <Search size={19} />

          <input
            type="text"
            placeholder="Search..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <button className="navbar-icon" aria-label="Notifications">
          <Bell size={21} />
        </button>

        <div className="navbar-profile">
          <UserCircle size={28} />
          <span>Shopkeeper</span>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
