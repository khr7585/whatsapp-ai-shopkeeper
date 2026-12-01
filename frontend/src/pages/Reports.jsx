import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import {
  FileText,
  IndianRupee,
  ShoppingBag,
  Package,
  RefreshCw,
  Download,
} from "lucide-react";

import API from "../services/api";
import "./Reports.css";

function Reports() {
  const [summary, setSummary] = useState({
    total_sales: 0,
    total_revenue: 0,
    total_quantity: 0,
    paid_amount: 0,
    pending_amount: 0,
  });

  const [topProducts, setTopProducts] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [payments, setPayments] = useState({
    paid: { count: 0, amount: 0 },
    pending: { count: 0, amount: 0 },
  });

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const formatCurrency = (amount) =>
    `₹${Number(amount || 0).toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    })}`;

  const fetchReports = async () => {
    try {
      setLoading(true);
      setError("");

      const params = {};

      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;

      const [summaryRes, productsRes, stockRes, paymentsRes] =
        await Promise.all([
          API.get("/reports/summary", { params }),
          API.get("/reports/top-products", { params }),
          API.get("/reports/low-stock"),
          API.get("/reports/payments", { params }),
        ]);

      setSummary(summaryRes.data);
      setTopProducts(productsRes.data);
      setLowStock(stockRes.data);
      setPayments(paymentsRes.data);
    } catch (err) {
      console.error("Reports error:", err);
      setError(
        err.response?.data?.detail ||
          "Unable to load reports. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const paymentData = [
    {
      name: "Paid",
      value: payments.paid.amount,
    },
    {
      name: "Pending",
      value: payments.pending.amount,
    },
  ];

  const exportCSV = () => {
    const rows = [
      ["Report", "Value"],
      ["Total Sales", summary.total_sales],
      ["Total Revenue", summary.total_revenue],
      ["Total Quantity Sold", summary.total_quantity],
      ["Paid Amount", summary.paid_amount],
      ["Pending Amount", summary.pending_amount],
      [],
      ["Top Selling Products"],
      ["Product Name", "Quantity Sold", "Revenue"],
      ...topProducts.map((product) => [
        product.product_name,
        product.quantity_sold,
        product.total_revenue,
      ]),
      [],
      ["Low Stock Products"],
      ["Product Name", "Category", "Stock", "Low Stock Limit"],
      ...lowStock.map((product) => [
        product.product_name,
        product.category,
        product.stock,
        product.low_stock_limit,
      ]),
    ];

    const csv = rows
      .map((row) =>
        row
          .map((value) => {
            const safeValue = String(value ?? "").replace(/"/g, '""');
            return `"${safeValue}"`;
          })
          .join(","),
      )
      .join("\n");

    const blob = new Blob([csv], {
      type: "text/csv;charset=utf-8;",
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "shopkeeper-reports.csv";
    link.click();

    URL.revokeObjectURL(url);
  };

  return (
    <div className="reports-page">
      <div className="reports-header">
        <div>
          <h1>Reports & Analytics</h1>
          <p>Track your shop performance and business growth.</p>
        </div>

        <button
          className="reports-export-btn"
          onClick={exportCSV}
          disabled={loading}
        >
          <Download size={18} />
          Export CSV
        </button>
      </div>

      <div className="reports-filters">
        <div>
          <label>Start Date</label>
          <input
            type="date"
            value={startDate}
            max={endDate || undefined}
            onChange={(e) => setStartDate(e.target.value)}
          />
        </div>

        <div>
          <label>End Date</label>
          <input
            type="date"
            value={endDate}
            min={startDate || undefined}
            onChange={(e) => setEndDate(e.target.value)}
          />
        </div>

        <button onClick={fetchReports} disabled={loading}>
          <RefreshCw size={16} />
          Apply Filter
        </button>

        <button
          className="reports-reset-btn"
          onClick={() => {
            setStartDate("");
            setEndDate("");
            setTimeout(fetchReports, 0);
          }}
        >
          Reset
        </button>
      </div>

      {error && <div className="reports-error">{error}</div>}

      {loading ? (
        <div className="reports-loading">Loading reports...</div>
      ) : (
        <>
          <div className="reports-stats">
            <div className="report-stat-card">
              <div className="report-stat-icon">
                <FileText />
              </div>
              <div>
                <p>Total Sales</p>
                <h2>{summary.total_sales}</h2>
              </div>
            </div>

            <div className="report-stat-card">
              <div className="report-stat-icon">
                <IndianRupee />
              </div>
              <div>
                <p>Total Revenue</p>
                <h2>{formatCurrency(summary.total_revenue)}</h2>
              </div>
            </div>

            <div className="report-stat-card">
              <div className="report-stat-icon">
                <ShoppingBag />
              </div>
              <div>
                <p>Quantity Sold</p>
                <h2>{summary.total_quantity}</h2>
              </div>
            </div>

            <div className="report-stat-card">
              <div className="report-stat-icon">
                <Package />
              </div>
              <div>
                <p>Low Stock Products</p>
                <h2>{lowStock.length}</h2>
              </div>
            </div>
          </div>

          <div className="reports-charts">
            <div className="reports-card">
              <h3>Top-Selling Products</h3>

              {topProducts.length === 0 ? (
                <p className="reports-empty">No sales data available.</p>
              ) : (
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={topProducts}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="product_name" tick={{ fontSize: 11 }} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="quantity_sold" name="Quantity Sold" />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>

            <div className="reports-card">
              <h3>Payment Overview</h3>

              {paymentData.every((item) => item.value === 0) ? (
                <p className="reports-empty">No payment data available.</p>
              ) : (
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={paymentData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={90}
                      label
                    >
                      {paymentData.map((entry, index) => (
                        <Cell
                          key={entry.name}
                          fill={index === 0 ? "#16a34a" : "#f59e0b"}
                        />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => formatCurrency(value)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="reports-payment-cards">
            <div className="reports-card">
              <h3>Paid Payments</h3>
              <h2>{formatCurrency(payments.paid.amount)}</h2>
              <p>{payments.paid.count} transactions</p>
            </div>

            <div className="reports-card">
              <h3>Pending Payments</h3>
              <h2>{formatCurrency(payments.pending.amount)}</h2>
              <p>{payments.pending.count} transactions</p>
            </div>
          </div>

          <div className="reports-card reports-table-card">
            <h3>Low Stock Products</h3>

            {lowStock.length === 0 ? (
              <p className="reports-empty">No low-stock products.</p>
            ) : (
              <div className="reports-table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Category</th>
                      <th>Available Stock</th>
                      <th>Low Stock Limit</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {lowStock.map((product) => (
                      <tr key={product.id}>
                        <td>{product.product_name}</td>
                        <td>{product.category}</td>
                        <td>{product.stock}</td>
                        <td>{product.low_stock_limit}</td>
                        <td>
                          <span className="low-stock-badge">Low Stock</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

export default Reports;
