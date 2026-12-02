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

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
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
    </div>
  );
}

export default Settings;
