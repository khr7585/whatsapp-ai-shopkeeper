import { useEffect, useState } from "react";
import {
  Search,
  RefreshCw,
  Package,
  Plus,
  X,
  Pencil,
  Trash2,
  Boxes,
  AlertTriangle,
} from "lucide-react";
import API from "../services/api";
import "./Inventory.css";

const initialForm = {
  product_name: "",
  category: "",
  price: "",
  stock: "",
  low_stock_limit: "5",
};

function Inventory() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState("");
  const [editingProduct, setEditingProduct] = useState(null);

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

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleAddProduct = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    try {
      setSaving(true);

      const productData = {
        product_name: form.product_name.trim(),
        category: form.category.trim(),
        price: Number(form.price),
        stock: Number(form.stock),
        low_stock_limit: Number(form.low_stock_limit),
      };

      await API.post("/products/", productData);

      setSuccess("Product added successfully!");
      setEditingProduct(null);
      setForm(initialForm);
      setShowForm(false);

      await fetchProducts();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to add product.");
    } finally {
      setSaving(false);
    }
  };

  const openEditForm = (product) => {
    setError("");
    setSuccess("");

    setEditingProduct(product);

    setForm({
      product_name: product.product_name,
      category: product.category,
      price: String(product.price),
      stock: String(product.stock),
      low_stock_limit: String(product.low_stock_limit),
    });

    setShowForm(true);
  };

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
  const totalStockUnits = products.reduce(
    (total, product) => total + Number(product.stock),
    0,
  );

  const lowStockCount = products.filter(
    (product) => product.stock <= product.low_stock_limit,
  ).length;
  const handleEditProduct = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    try {
      setSaving(true);

      const productData = {
        product_name: form.product_name.trim(),
        category: form.category.trim(),
        price: Number(form.price),
        stock: Number(form.stock),
        low_stock_limit: Number(form.low_stock_limit),
      };

      await API.put(`/products/${editingProduct.id}`, productData);

      setSuccess("Product updated successfully!");
      setEditingProduct(null);
      setShowForm(false);
      setForm(initialForm);

      await fetchProducts();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to update product.");
    } finally {
      setSaving(false);
    }
  };
  const handleDeleteProduct = async (product) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${product.product_name}"?`,
    );

    if (!confirmed) return;

    try {
      setError("");
      setSuccess("");

      await API.delete(`/products/${product.id}`);

      setSuccess(`${product.product_name} deleted successfully!`);

      await fetchProducts();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to delete product.");
    }
  };

  return (
    <div className="inventory-page">
      <div className="inventory-heading">
        <div>
          <h1>Inventory Management</h1>
          <p>Manage and monitor your shop products.</p>
        </div>

        <div className="inventory-actions">
          <button className="inventory-refresh" onClick={fetchProducts}>
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            className="add-product-button"
            onClick={() => {
              setError("");
              setSuccess("");
              setEditingProduct(null);
              setForm(initialForm);
              setShowForm(true);
            }}
          >
            <Plus size={18} />
            Add Product
          </button>
        </div>
      </div>

      {error && <p className="inventory-error">{error}</p>}
      {success && <p className="inventory-success">{success}</p>}

      <div className="inventory-stats">
        <div className="inventory-stat-card">
          <Package size={25} />
          <div>
            <p>Total Products</p>
            <h2>{products.length}</h2>
          </div>
        </div>

        <div className="inventory-stat-card">
          <Boxes size={25} />
          <div>
            <p>Total Stock Units</p>
            <h2>{totalStockUnits}</h2>
          </div>
        </div>

        <div className="inventory-stat-card">
          <AlertTriangle size={25} />
          <div>
            <p>Low Stock Products</p>
            <h2>{lowStockCount}</h2>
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
                  <th>Actions</th>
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
                      <td>
                        <div className="product-action-buttons">
                          <button
                            type="button"
                            className="edit-product-button"
                            onClick={() => openEditForm(product)}
                            aria-label={`Edit ${product.product_name}`}
                          >
                            <Pencil size={16} />
                            Edit
                          </button>

                          <button
                            type="button"
                            className="delete-product-button"
                            onClick={() => handleDeleteProduct(product)}
                            aria-label={`Delete ${product.product_name}`}
                          >
                            <Trash2 size={16} />
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showForm && (
        <div className="product-modal-overlay">
          <div className="product-modal">
            <div className="product-modal-header">
              <div>
                <h2>{editingProduct ? "Edit Product" : "Add New Product"}</h2>
                <p>Enter your product details below.</p>
              </div>

              <button
                type="button"
                className="modal-close"
                onClick={() => setShowForm(false)}
                aria-label="Close form"
              >
                <X size={22} />
              </button>
            </div>

            <form
              onSubmit={editingProduct ? handleEditProduct : handleAddProduct}
            >
              <div className="product-form-group">
                <label>Product Name</label>
                <input
                  type="text"
                  name="product_name"
                  placeholder="Enter product name"
                  value={form.product_name}
                  onChange={handleChange}
                  minLength="2"
                  maxLength="100"
                  required
                />
              </div>

              <div className="product-form-group">
                <label>Category</label>
                <input
                  type="text"
                  name="category"
                  placeholder="Enter category"
                  value={form.category}
                  onChange={handleChange}
                  minLength="2"
                  maxLength="50"
                  required
                />
              </div>

              <div className="product-form-row">
                <div className="product-form-group">
                  <label>Price (₹)</label>
                  <input
                    type="number"
                    name="price"
                    placeholder="0.00"
                    value={form.price}
                    onChange={handleChange}
                    min="0.01"
                    step="0.01"
                    required
                  />
                </div>

                <div className="product-form-group">
                  <label>Stock Quantity</label>
                  <input
                    type="number"
                    name="stock"
                    placeholder="0"
                    value={form.stock}
                    onChange={handleChange}
                    min="0"
                    step="1"
                    required
                  />
                </div>
              </div>

              <div className="product-form-group">
                <label>Low Stock Alert Limit</label>
                <input
                  type="number"
                  name="low_stock_limit"
                  value={form.low_stock_limit}
                  onChange={handleChange}
                  min="0"
                  step="1"
                  required
                />
              </div>

              <div className="product-form-actions">
                <button
                  type="button"
                  className="cancel-product-button"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="save-product-button"
                  disabled={saving}
                >
                  {saving
                    ? "Saving..."
                    : editingProduct
                      ? "Update Product"
                      : "Save Product"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Inventory;
