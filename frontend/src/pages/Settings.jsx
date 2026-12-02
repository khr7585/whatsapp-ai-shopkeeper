import { useEffect, useState } from "react";
import API from "../services/api";
import "./Settings.css";

function Settings() {
  const [settings, setSettings] = useState(null);

  const [formData, setFormData] = useState({
    name: "",
    email: "",
    shop_name: "",
    phone: "",
    address: "",
  });

  const [preferences, setPreferences] = useState({
    language: "English",
    notifications: {
      sales_alerts: true,
      low_stock_alerts: true,
      payment_alerts: true,
    },
  });

  const [passwordData, setPasswordData] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savingPreferences, setSavingPreferences] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const fetchSettings = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await API.get("/settings/");

      setSettings(response.data);

      setFormData({
        name: response.data.name || "",
        email: response.data.email || "",
        shop_name: response.data.shop_name || "",
        phone: response.data.phone || "",
        address: response.data.address || "",
      });

      setPreferences({
        language: response.data.language || "English",
        notifications: {
          sales_alerts: response.data.notifications?.sales_alerts ?? true,
          low_stock_alerts:
            response.data.notifications?.low_stock_alerts ?? true,
          payment_alerts: response.data.notifications?.payment_alerts ?? true,
        },
      });
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSettings();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();

    try {
      setSaving(true);
      setMessage("");
      setError("");

      const response = await API.put("/settings/profile", formData);

      setMessage(response.data.message);
      await fetchSettings();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to update profile");
    } finally {
      setSaving(false);
    }
  };

  const handleLanguageChange = (e) => {
    setPreferences((prev) => ({
      ...prev,
      language: e.target.value,
    }));
  };

  const handleNotificationChange = (e) => {
    const { name, checked } = e.target;

    setPreferences((prev) => ({
      ...prev,
      notifications: {
        ...prev.notifications,
        [name]: checked,
      },
    }));
  };

  const handleSavePreferences = async () => {
    try {
      setSavingPreferences(true);
      setMessage("");
      setError("");

      const response = await API.put("/settings/preferences", preferences);

      setMessage(response.data.message);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to update preferences");
    } finally {
      setSavingPreferences(false);
    }
  };

  const handlePasswordChange = (e) => {
    const { name, value } = e.target;

    setPasswordData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();

    setMessage("");
    setError("");

    if (passwordData.new_password.length < 8) {
      setError("New password must contain at least 8 characters.");
      return;
    }

    if (passwordData.new_password !== passwordData.confirm_password) {
      setError("New password and confirm password do not match.");
      return;
    }

    if (passwordData.current_password === passwordData.new_password) {
      setError("New password must be different from current password.");
      return;
    }

    try {
      setChangingPassword(true);

      const response = await API.put("/settings/change-password", {
        current_password: passwordData.current_password,
        new_password: passwordData.new_password,
      });

      setMessage(response.data.message);

      setPasswordData({
        current_password: "",
        new_password: "",
        confirm_password: "",
      });
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to change password");
    } finally {
      setChangingPassword(false);
    }
  };

  if (loading) {
    return <div className="settings-loading">Loading settings...</div>;
  }

  if (!settings) {
    return (
      <div className="settings-error">{error || "Unable to load settings"}</div>
    );
  }

  return (
    <div className="settings-page">
      <div className="settings-header">
        <div>
          <h1>Settings</h1>
          <p>Manage your account, shop and preferences.</p>
        </div>
      </div>

      {message && <div className="settings-success">{message}</div>}
      {error && <div className="settings-error">{error}</div>}

      <form onSubmit={handleSaveProfile}>
        <div className="settings-card">
          <h2>Account Information</h2>
          <p>Update your personal account details.</p>

          <div className="settings-field">
            <label>Name</label>
            <input
              type="text"
              name="name"
              value={formData.name}
              onChange={handleChange}
              minLength={2}
              required
            />
          </div>

          <div className="settings-field">
            <label>Email</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
            />
          </div>
        </div>

        <div className="settings-card">
          <h2>Shop Information</h2>
          <p>Manage your shop details.</p>

          <div className="settings-field">
            <label>Shop Name</label>
            <input
              type="text"
              name="shop_name"
              value={formData.shop_name}
              onChange={handleChange}
              placeholder="Enter your shop name"
            />
          </div>

          <div className="settings-field">
            <label>Phone Number</label>
            <input
              type="tel"
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              placeholder="Enter phone number"
            />
          </div>

          <div className="settings-field">
            <label>Shop Address</label>
            <textarea
              name="address"
              value={formData.address}
              onChange={handleChange}
              placeholder="Enter shop address"
            />
          </div>

          <button type="submit" className="settings-save-btn" disabled={saving}>
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </form>

      <div className="settings-card">
        <h2>Language Preferences</h2>
        <p>Select your preferred assistant language.</p>

        <div className="settings-field">
          <label>Preferred Language</label>
          <select value={preferences.language} onChange={handleLanguageChange}>
            <option value="English">English</option>
            <option value="Telugu">Telugu</option>
            <option value="Hindi">Hindi</option>
          </select>
        </div>
      </div>

      <div className="settings-card">
        <h2>Notification Preferences</h2>
        <p>Choose which notifications you want to receive.</p>

        <div className="notification-option">
          <div>
            <h4>Sales Alerts</h4>
            <p>Receive notifications when a sale is recorded.</p>
          </div>

          <input
            type="checkbox"
            name="sales_alerts"
            checked={preferences.notifications.sales_alerts}
            onChange={handleNotificationChange}
          />
        </div>

        <div className="notification-option">
          <div>
            <h4>Low Stock Alerts</h4>
            <p>Get notified when products have low stock.</p>
          </div>

          <input
            type="checkbox"
            name="low_stock_alerts"
            checked={preferences.notifications.low_stock_alerts}
            onChange={handleNotificationChange}
          />
        </div>

        <div className="notification-option">
          <div>
            <h4>Payment Alerts</h4>
            <p>Receive notifications about payment updates.</p>
          </div>

          <input
            type="checkbox"
            name="payment_alerts"
            checked={preferences.notifications.payment_alerts}
            onChange={handleNotificationChange}
          />
        </div>

        <button
          type="button"
          className="settings-save-btn"
          onClick={handleSavePreferences}
          disabled={savingPreferences}
        >
          {savingPreferences ? "Saving..." : "Save Preferences"}
        </button>
      </div>

      <div className="settings-card">
        <h2>Change Password</h2>
        <p>Update your account password to keep your account secure.</p>

        <form onSubmit={handleChangePassword}>
          <div className="settings-field">
            <label>Current Password</label>
            <input
              type="password"
              name="current_password"
              value={passwordData.current_password}
              onChange={handlePasswordChange}
              placeholder="Enter current password"
              autoComplete="current-password"
              required
            />
          </div>

          <div className="settings-field">
            <label>New Password</label>
            <input
              type="password"
              name="new_password"
              value={passwordData.new_password}
              onChange={handlePasswordChange}
              placeholder="Enter new password"
              minLength={8}
              autoComplete="new-password"
              required
            />
          </div>

          <div className="settings-field">
            <label>Confirm New Password</label>
            <input
              type="password"
              name="confirm_password"
              value={passwordData.confirm_password}
              onChange={handlePasswordChange}
              placeholder="Confirm new password"
              minLength={8}
              autoComplete="new-password"
              required
            />
          </div>

          <button
            type="submit"
            className="settings-save-btn"
            disabled={changingPassword}
          >
            {changingPassword ? "Updating..." : "Update Password"}
          </button>
        </form>
      </div>
    </div>
  );
}

export default Settings;
