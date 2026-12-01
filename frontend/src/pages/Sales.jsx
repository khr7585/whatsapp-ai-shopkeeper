import { useEffect, useState } from "react";
import {
  Search,
  RefreshCw,
  ShoppingCart,
  IndianRupee,
  Receipt,
  Plus,
  X,
  Eye,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import API from "../services/api";
import "./Sales.css";

const initialForm = {
  product_id: "",
  quantity: "",
  payment_status: "paid",
};

function Sales() {
  const [sales, setSales] = useState([]);
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [saving, setSaving] = useState(false);
  const [selectedSale, setSelectedSale] = useState(null);
  const [detailsLoading, setDetailsLoading] = useState(false);

  const fetchSales = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await API.get("/sales/");
      setSales(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load sales.");
    } finally {
      setLoading(false);
    }
  };

  const fetchProducts = async () => {
    try {
      const response = await API.get("/products/");
      setProducts(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load products.");
    }
  };

  useEffect(() => {
    fetchSales();
    fetchProducts();
  }, []);

  const selectedProduct = products.find(
    (product) => product.id === form.product_id,
  );

  const totalAmount = selectedProduct
    ? Number(selectedProduct.price) * Number(form.quantity || 0)
    : 0;

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleCreateSale = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");

    if (!selectedProduct) {
      setError("Please select a product.");
      return;
    }

    if (Number(form.quantity) > selectedProduct.stock) {
      setError("Insufficient stock available.");
      return;
    }

    try {
      setSaving(true);

      await API.post("/sales/", {
        product_id: form.product_id,
        quantity: Number(form.quantity),
        payment_status: form.payment_status,
      });

      setSuccess("Sale recorded successfully!");

      setForm(initialForm);
      setShowForm(false);

      await Promise.all([fetchSales(), fetchProducts()]);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to record sale.");
    } finally {
      setSaving(false);
    }
  };

  const filteredSales = sales.filter((sale) => {
    const matchesSearch = sale.product_name
      .toLowerCase()
      .includes(search.toLowerCase());

    const matchesFilter = filter === "all" || sale.payment_status === filter;

    return matchesSearch && matchesFilter;
  });

  const totalRevenue = sales.reduce(
    (total, sale) => total + Number(sale.total_amount || 0),
    0,
  );

  const paidAmount = sales
    .filter((sale) => sale.payment_status === "paid")
    .reduce((total, sale) => total + Number(sale.total_amount || 0), 0);

  const pendingAmount = sales
    .filter((sale) => sale.payment_status === "pending")
    .reduce((total, sale) => total + Number(sale.total_amount || 0), 0);
  const dailySalesData = (() => {
    const days = [];

    for (let i = 6; i >= 0; i--) {
      const date = new Date();
      date.setHours(0, 0, 0, 0);
      date.setDate(date.getDate() - i);

      const dateKey = [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0"),
      ].join("-");

      const daySales = sales.filter((sale) => {
        if (!sale.created_at) return false;

        const saleDate = new Date(sale.created_at);

        const saleKey = [
          saleDate.getFullYear(),
          String(saleDate.getMonth() + 1).padStart(2, "0"),
          String(saleDate.getDate()).padStart(2, "0"),
        ].join("-");

        return saleKey === dateKey;
      });

      const revenue = daySales.reduce(
        (total, sale) => total + Number(sale.total_amount || 0),
        0,
      );

      days.push({
        date: date.toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
        }),
        revenue,
      });
    }

    return days;
  })();

  const paymentData = [
    {
      name: "Paid",
      value: paidAmount,
    },
    {
      name: "Pending",
      value: pendingAmount,
    },
  ].filter((item) => item.value > 0);
  const handleViewDetails = async (saleId) => {
    try {
      setDetailsLoading(true);
      setError("");

      const response = await API.get(`/sales/${saleId}`);

      setSelectedSale(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load sale details.");
    } finally {
      setDetailsLoading(false);
    }
  };

  return (
    <div className="sales-page">
      <div className="sales-heading">
        <div>
          <h1>Sales Management</h1>
          <p>Monitor and manage your shop sales.</p>
        </div>

        <div className="sales-actions">
          <button className="sales-refresh" onClick={fetchSales}>
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            className="add-sale-button"
            onClick={() => {
              setError("");
              setSuccess("");
              setForm(initialForm);
              setShowForm(true);
            }}
          >
            <Plus size={18} />
            Record Sale
          </button>
        </div>
      </div>

      {error && <p className="sales-error">{error}</p>}
      {success && <p className="sales-success">{success}</p>}

      <div className="sales-stats">
        <div className="sales-stat-card">
          <ShoppingCart size={25} />
          <div>
            <p>Total Sales</p>
            <h2>{sales.length}</h2>
          </div>
        </div>

        <div className="sales-stat-card">
          <IndianRupee size={25} />
          <div>
            <p>Total Sales Amount</p>
            <h2>₹{totalRevenue.toFixed(2)}</h2>
          </div>
        </div>

        <div className="sales-stat-card">
          <Receipt size={25} />
          <div>
            <p>Paid Amount</p>
            <h2>₹{paidAmount.toFixed(2)}</h2>
          </div>
        </div>

        <div className="sales-stat-card">
          <IndianRupee size={25} />
          <div>
            <p>Pending Amount</p>
            <h2>₹{pendingAmount.toFixed(2)}</h2>
          </div>
        </div>
      </div>
      <div className="sales-analytics">
        <section className="sales-chart-panel">
          <div className="sales-chart-heading">
            <h2>Daily Revenue</h2>
            <p>Revenue generated during the last 7 days</p>
          </div>

          <div className="sales-chart">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={dailySalesData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />

                <XAxis dataKey="date" />

                <YAxis tickFormatter={(value) => `₹${value}`} />

                <Tooltip
                  formatter={(value) => [
                    `₹${Number(value).toFixed(2)}`,
                    "Revenue",
                  ]}
                />

                <Bar dataKey="revenue" fill="#16a34a" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="sales-chart-panel">
          <div className="sales-chart-heading">
            <h2>Payment Overview</h2>
            <p>Paid and pending payment amounts</p>
          </div>

          {paymentData.length === 0 ? (
            <p className="sales-message">No payment data available.</p>
          ) : (
            <div className="payment-chart">
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={paymentData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={95}
                    label={({ name, percent }) =>
                      `${name} ${(percent * 100).toFixed(0)}%`
                    }
                  >
                    <Cell fill="#16a34a" />
                    <Cell fill="#f59e0b" />
                  </Pie>

                  <Tooltip
                    formatter={(value) => `₹${Number(value).toFixed(2)}`}
                  />

                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>
      <div className="sales-toolbar">
        <div className="sales-search">
          <Search size={19} />
          <input
            type="text"
            placeholder="Search by product name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All Payments</option>
          <option value="paid">Paid</option>
          <option value="pending">Pending</option>
        </select>
      </div>

      <div className="sales-table-panel">
        <h2>Sales History</h2>

        {loading ? (
          <p className="sales-message">Loading sales...</p>
        ) : filteredSales.length === 0 ? (
          <p className="sales-message">
            {sales.length === 0
              ? "No sales recorded yet."
              : "No matching sales found."}
          </p>
        ) : (
          <div className="sales-table-wrapper">
            <table className="sales-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Quantity</th>
                  <th>Unit Price</th>
                  <th>Total Amount</th>
                  <th>Payment Status</th>
                  <th>Date</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredSales.map((sale) => (
                  <tr key={sale.id}>
                    <td>{sale.product_name}</td>
                    <td>{sale.quantity}</td>
                    <td>₹{Number(sale.unit_price).toFixed(2)}</td>
                    <td>₹{Number(sale.total_amount).toFixed(2)}</td>
                    <td>
                      <span className={`sales-status ${sale.payment_status}`}>
                        {sale.payment_status}
                      </span>
                    </td>
                    <td>
                      {sale.created_at
                        ? new Date(sale.created_at).toLocaleDateString("en-IN")
                        : "—"}
                    </td>
                    <td>
                      <button
                        className="view-sale-button"
                        onClick={() => handleViewDetails(sale.id)}
                      >
                        <Eye size={16} />
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showForm && (
        <div className="sale-modal-overlay">
          <div className="sale-modal">
            <div className="sale-modal-header">
              <div>
                <h2>Record New Sale</h2>
                <p>Enter the sale details below.</p>
              </div>

              <button
                type="button"
                className="sale-modal-close"
                onClick={() => setShowForm(false)}
                aria-label="Close form"
              >
                <X size={22} />
              </button>
            </div>

            <form onSubmit={handleCreateSale}>
              <div className="sale-form-group">
                <label>Select Product</label>

                <select
                  name="product_id"
                  value={form.product_id}
                  onChange={handleChange}
                  required
                >
                  <option value="">Choose a product</option>

                  {products.map((product) => (
                    <option
                      key={product.id}
                      value={product.id}
                      disabled={product.stock <= 0}
                    >
                      {product.product_name} — Stock: {product.stock}
                    </option>
                  ))}
                </select>
              </div>

              {selectedProduct && (
                <div className="selected-product-info">
                  <p>Available Stock: {selectedProduct.stock}</p>
                  <p>Unit Price: ₹{Number(selectedProduct.price).toFixed(2)}</p>
                </div>
              )}

              <div className="sale-form-group">
                <label>Quantity</label>

                <input
                  type="number"
                  name="quantity"
                  value={form.quantity}
                  onChange={handleChange}
                  min="1"
                  max={selectedProduct?.stock || undefined}
                  step="1"
                  placeholder="Enter quantity"
                  required
                />
              </div>

              <div className="sale-form-group">
                <label>Payment Status</label>

                <select
                  name="payment_status"
                  value={form.payment_status}
                  onChange={handleChange}
                >
                  <option value="paid">Paid</option>
                  <option value="pending">Pending</option>
                </select>
              </div>

              <div className="sale-total-box">
                <span>Total Amount</span>
                <h2>₹{totalAmount.toFixed(2)}</h2>
              </div>

              <div className="sale-form-actions">
                <button
                  type="button"
                  className="sale-cancel-button"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="sale-submit-button"
                  disabled={saving || !products.length}
                >
                  {saving ? "Recording..." : "Record Sale"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {selectedSale && (
        <div
          className="sale-modal-overlay"
          onClick={() => setSelectedSale(null)}
        >
          <div className="sale-modal" onClick={(e) => e.stopPropagation()}>
            <div className="sale-modal-header">
              <div>
                <h2>Sale Details</h2>
                <p>Complete information about this sale.</p>
              </div>

              <button
                className="sale-modal-close"
                onClick={() => setSelectedSale(null)}
              >
                <X size={22} />
              </button>
            </div>

            <div className="sale-details-list">
              <div>
                <span>Sale ID</span>
                <strong>{selectedSale.id}</strong>
              </div>

              <div>
                <span>Product Name</span>
                <strong>{selectedSale.product_name}</strong>
              </div>

              <div>
                <span>Product ID</span>
                <strong>{selectedSale.product_id}</strong>
              </div>

              <div>
                <span>Quantity</span>
                <strong>{selectedSale.quantity}</strong>
              </div>

              <div>
                <span>Unit Price</span>
                <strong>₹{Number(selectedSale.unit_price).toFixed(2)}</strong>
              </div>

              <div>
                <span>Total Amount</span>
                <strong>₹{Number(selectedSale.total_amount).toFixed(2)}</strong>
              </div>

              <div>
                <span>Payment Status</span>
                <span className={`sales-status ${selectedSale.payment_status}`}>
                  {selectedSale.payment_status}
                </span>
              </div>

              <div>
                <span>Sale Date</span>
                <strong>
                  {selectedSale.created_at
                    ? new Date(selectedSale.created_at).toLocaleString("en-IN")
                    : "Not available"}
                </strong>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Sales;
