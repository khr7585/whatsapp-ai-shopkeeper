import { useEffect, useState } from "react";
import { Search, RefreshCw, Package } from "lucide-react";
import API from "../services/api";
import "./Inventory.css";

function Inventory() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchProducts = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await API.get("/products/");
      setProducts(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load products.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, []);

  const filteredProducts = products.filter((product) => {
    const matchesSearch =
      product.product_name.toLowerCase().includes(search.toLowerCase()) ||
      product.category.toLowerCase().includes(search.toLowerCase());

    const matchesFilter =
      filter === "all" ||
      (filter === "low" && product.stock <= product.low_stock_limit) ||
      (filter === "available" && product.stock > product.low_stock_limit);

    return matchesSearch && matchesFilter;
  });

  const totalStockValue = products.reduce(
    (total, product) => total + Number(product.price) * Number(product.stock),
    0,
  );

  return (
    <div className="inventory-page">
      <div className="inventory-heading">
        <div>
          <h1>Inventory Management</h1>
          <p>Manage and monitor your shop products.</p>
        </div>

        <button className="inventory-refresh" onClick={fetchProducts}>
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      <div className="inventory-stats">
        <div className="inventory-stat-card">
          <Package size={25} />
          <div>
            <p>Total Products</p>
            <h2>{products.length}</h2>
          </div>
        </div>

        <div className="inventory-stat-card">
          <Package size={25} />
          <div>
            <p>Total Stock Value</p>
            <h2>₹{totalStockValue.toFixed(2)}</h2>
          </div>
        </div>
      </div>

      <div className="inventory-toolbar">
        <div className="inventory-search">
          <Search size={19} />
          <input
            type="text"
            placeholder="Search products or categories..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All Products</option>
          <option value="low">Low Stock</option>
          <option value="available">Sufficient Stock</option>
        </select>
      </div>

      {error && <p className="inventory-error">{error}</p>}

      <div className="inventory-table-panel">
        <h2>Product List</h2>

        {loading ? (
          <p className="inventory-message">Loading products...</p>
        ) : filteredProducts.length === 0 ? (
          <p className="inventory-message">
            {products.length === 0
              ? "No products added yet."
              : "No matching products found."}
          </p>
        ) : (
          <div className="inventory-table-wrapper">
            <table className="inventory-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Category</th>
                  <th>Price</th>
                  <th>Stock</th>
                  <th>Stock Status</th>
                </tr>
              </thead>

              <tbody>
                {filteredProducts.map((product) => {
                  const isLowStock = product.stock <= product.low_stock_limit;

                  return (
                    <tr key={product.id}>
                      <td>{product.product_name}</td>
                      <td>{product.category}</td>
                      <td>₹{Number(product.price).toFixed(2)}</td>
                      <td>{product.stock}</td>
                      <td>
                        <span
                          className={
                            isLowStock
                              ? "stock-badge low"
                              : "stock-badge available"
                          }
                        >
                          {isLowStock ? "Low Stock" : "Available"}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default Inventory;
