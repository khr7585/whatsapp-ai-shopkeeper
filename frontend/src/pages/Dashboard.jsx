import { useEffect, useState } from "react";
import {
  Package,
  ShoppingCart,
  IndianRupee,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import API from "../services/api";
import "./Dashboard.css";

function Dashboard() {
  const [products, setProducts] = useState([]);
  const [lowStockProducts, setLowStockProducts] = useState([]);
  const [sales, setSales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    try {
      setLoading(true);
      setError("");

      const [productsResponse, lowStockResponse, salesResponse] =
        await Promise.all([
          API.get("/products/"),
          API.get("/products/low-stock"),
          API.get("/sales/"),
        ]);

      setProducts(
        Array.isArray(productsResponse.data) ? productsResponse.data : [],
      );
      setLowStockProducts(
        Array.isArray(lowStockResponse.data) ? lowStockResponse.data : [],
      );
      setSales(Array.isArray(salesResponse.data) ? salesResponse.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const today = new Date().toDateString();

  const todaySales = sales.filter((sale) => {
    if (!sale.created_at) return false;
    return new Date(sale.created_at).toDateString() === today;
  });

  const todayRevenue = todaySales.reduce(
    (total, sale) => total + Number(sale.total_amount || 0),
    0,
  );
  const salesChartData = (() => {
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

      const revenue = sales
        .filter((sale) => {
          if (!sale.created_at) return false;

          const saleDate = new Date(sale.created_at);

          const saleKey = [
            saleDate.getFullYear(),
            String(saleDate.getMonth() + 1).padStart(2, "0"),
            String(saleDate.getDate()).padStart(2, "0"),
          ].join("-");

          return saleKey === dateKey;
        })
        .reduce((total, sale) => total + Number(sale.total_amount || 0), 0);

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

  const cards = [
    {
      title: "Total Products",
      value: products.length,
      icon: Package,
    },
    {
      title: "Sales Today",
      value: todaySales.length,
      icon: ShoppingCart,
    },
    {
      title: "Revenue Today",
      value: `₹${todayRevenue.toFixed(2)}`,
      icon: IndianRupee,
    },
    {
      title: "Low Stock Products",
      value: lowStockProducts.length,
      icon: AlertTriangle,
    },
  ];

  if (loading) {
    return <div className="dashboard-message">Loading dashboard...</div>;
  }

  return (
    <div className="dashboard-page">
      <div className="dashboard-heading">
        <div>
          <h1>Dashboard</h1>
          <p>Overview of your shop's performance.</p>
        </div>

        <button className="refresh-button" onClick={loadDashboard}>
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {error && <p className="dashboard-error">{error}</p>}

      <div className="dashboard-cards">
        {cards.map((card) => {
          const Icon = card.icon;

          return (
            <div className="dashboard-card" key={card.title}>
              <div className="dashboard-card-icon">
                <Icon size={24} />
              </div>

              <div>
                <p>{card.title}</p>
                <h2>{card.value}</h2>
              </div>
            </div>
          );
        })}
      </div>
      <section className="sales-chart-panel">
        <div className="chart-heading">
          <div>
            <h2>Sales Overview</h2>
            <p>Revenue generated during the last 7 days</p>
          </div>
        </div>

        <div className="sales-chart">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={salesChartData}>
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

      <div className="dashboard-sections">
        <section className="dashboard-panel">
          <h2>Recent Sales</h2>

          {sales.length === 0 ? (
            <p className="empty-message">No sales recorded yet.</p>
          ) : (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Product</th>
                    <th>Quantity</th>
                    <th>Amount</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  {sales.slice(0, 5).map((sale) => (
                    <tr key={sale.id}>
                      <td>{sale.product_name}</td>
                      <td>{sale.quantity}</td>
                      <td>₹{Number(sale.total_amount).toFixed(2)}</td>
                      <td>
                        <span
                          className={`payment-status ${sale.payment_status}`}
                        >
                          {sale.payment_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="dashboard-panel">
          <h2>Low Stock Alerts</h2>

          {lowStockProducts.length === 0 ? (
            <p className="empty-message">All products have sufficient stock.</p>
          ) : (
            <div className="low-stock-list">
              {lowStockProducts.slice(0, 5).map((product) => (
                <div className="low-stock-item" key={product.id}>
                  <div>
                    <h3>{product.product_name}</h3>
                    <p>{product.category}</p>
                  </div>

                  <span>{product.stock} left</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default Dashboard;
