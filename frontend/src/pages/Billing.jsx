import { useEffect, useState } from "react";
import {
  Plus,
  Trash2,
  Printer,
  FileText,
  RefreshCw,
  ShoppingCart,
  CheckCircle,
  History,
  Search,
  Eye,
  X,
  MessageCircle,
  Clock,
  Send,
  AlertCircle,
} from "lucide-react";

import API from "../services/api";
import "./Billing.css";

function Billing() {
  const [products, setProducts] = useState([]);
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");

  const [selectedProduct, setSelectedProduct] = useState("");
  const [quantity, setQuantity] = useState(1);

  const [cart, setCart] = useState([]);
  const [discount, setDiscount] = useState(0);

  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [sendingBillId, setSendingBillId] = useState(null);

  const [whatsappMessage, setWhatsappMessage] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [generatedBill, setGeneratedBill] = useState(null);
  const [bills, setBills] = useState([]);
  const [searchBill, setSearchBill] = useState("");

  const [selectedHistoryBill, setSelectedHistoryBill] = useState(null);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [deliverySummaries, setDeliverySummaries] = useState({});
  const [selectedDeliveries, setSelectedDeliveries] = useState([]);
  const [deliveryLoading, setDeliveryLoading] = useState(false);

  useEffect(() => {
    fetchProducts();
    fetchBills();
  }, []);

  // ==========================================
  // DELIVERY STATUS HELPERS
  // ==========================================

  const normalizeDeliveryStatus = (status) => {
    const value = String(status || "unknown").toLowerCase();

    if (["queued", "accepted", "scheduled", "sending"].includes(value)) {
      return "queued";
    }

    if (value === "sent") {
      return "sent";
    }

    if (value === "delivered" || value === "read") {
      return "delivered";
    }

    if (["failed", "undelivered", "canceled", "cancelled"].includes(value)) {
      return "failed";
    }

    return "unknown";
  };

  const getStatusLabel = (status) => {
    const normalized = normalizeDeliveryStatus(status);

    const labels = {
      queued: "Queued",
      sent: "Sent",
      delivered: "Delivered",
      failed: "Failed",
      unknown: "Unknown",
    };

    return labels[normalized];
  };

  const getStatusClass = (status) => {
    return `billing-status billing-status-${normalizeDeliveryStatus(status)}`;
  };

  const getLatestDelivery = (billId) => {
    const deliveries = deliverySummaries[billId] || [];

    return deliveries.length > 0 ? deliveries[0] : null;
  };

  // ==========================================
  // FETCH DELIVERY HISTORY FOR ONE BILL
  // ==========================================

  const fetchBillDeliveries = async (billId) => {
    try {
      const response = await API.get(`/billing/${billId}/deliveries`);

      const deliveries = response.data.deliveries || [];

      setDeliverySummaries((previous) => ({
        ...previous,
        [billId]: deliveries,
      }));

      return deliveries;
    } catch (err) {
      console.error("Delivery History Error:", err);
      return [];
    }
  };

  // ==========================================
  // LOAD DELIVERY SUMMARIES FOR BILL HISTORY
  // ==========================================

  const fetchAllDeliverySummaries = async (billList) => {
    if (!billList || billList.length === 0) {
      setDeliverySummaries({});
      return;
    }

    const results = await Promise.allSettled(
      billList.map(async (bill) => {
        const response = await API.get(`/billing/${bill.id}/deliveries`);

        return {
          billId: bill.id,
          deliveries: response.data.deliveries || [],
        };
      }),
    );

    const summaries = {};

    results.forEach((result) => {
      if (result.status === "fulfilled") {
        summaries[result.value.billId] = result.value.deliveries;
      }
    });

    setDeliverySummaries(summaries);
  };

  // ==========================================
  // DOWNLOAD INVOICE PDF
  // ==========================================

  const downloadInvoicePDF = async (bill) => {
    try {
      setError("");

      const response = await API.get(`/billing/${bill.id}/pdf`, {
        responseType: "blob",
      });

      const url = window.URL.createObjectURL(
        new Blob([response.data], {
          type: "application/pdf",
        }),
      );

      const link = document.createElement("a");

      link.href = url;
      link.download = `${bill.bill_number || "invoice"}.pdf`;

      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("PDF Download Error:", err);
      setError("Failed to download invoice PDF.");
    }
  };

  // ==========================================
  // SEND INVOICE THROUGH WHATSAPP
  // ==========================================

  const handleSendWhatsapp = async (bill) => {
    setError("");
    setWhatsappMessage("");
    setSuccess("");

    if (!bill?.customer_phone) {
      setError("Customer WhatsApp number is missing.");
      return;
    }

    if (!bill?.id) {
      setError("Invoice ID is missing.");
      return;
    }

    try {
      setSendingBillId(bill.id);

      const response = await API.post(`/billing/${bill.id}/send-whatsapp`);

      const message =
        response.data.message || "Invoice submitted to WhatsApp successfully.";

      setWhatsappMessage(message);

      // Refresh delivery information after sending.
      await fetchBillDeliveries(bill.id);

      // Refresh the history in case this is a newly generated invoice.
      await fetchBills();
    } catch (err) {
      console.error("WhatsApp Invoice Error:", err);

      setError(
        err.response?.data?.detail ||
          "Failed to send invoice through WhatsApp.",
      );

      // Even after an error, refresh delivery history.
      await fetchBillDeliveries(bill.id);
    } finally {
      setSendingBillId(null);
    }
  };

  // ==========================================
  // FETCH BILLING HISTORY
  // ==========================================

  const fetchBills = async () => {
    try {
      setHistoryLoading(true);

      const response = await API.get("/billing/");

      const billList = Array.isArray(response.data) ? response.data : [];

      setBills(billList);

      await fetchAllDeliverySummaries(billList);
    } catch (err) {
      console.error("Billing History Error:", err);
      setError("Failed to load billing history.");
    } finally {
      setHistoryLoading(false);
    }
  };

  // ==========================================
  // FILTER BILLING HISTORY
  // ==========================================

  const filteredBills = bills.filter((bill) => {
    const search = searchBill.toLowerCase().trim();

    return (
      (bill.bill_number || "").toLowerCase().includes(search) ||
      (bill.customer_name || "").toLowerCase().includes(search) ||
      (bill.customer_phone || "").includes(search)
    );
  });

  // ==========================================
  // OPEN INVOICE DETAILS AND DELIVERY HISTORY
  // ==========================================

  const openInvoiceDetails = async (bill) => {
    setSelectedHistoryBill(bill);
    setSelectedDeliveries([]);
    setDeliveryLoading(true);

    const deliveries = await fetchBillDeliveries(bill.id);

    setSelectedDeliveries(deliveries);
    setDeliveryLoading(false);
  };

  // ==========================================
  // REFRESH DELIVERY HISTORY
  // ==========================================

  const refreshDeliveryHistory = async () => {
    if (!selectedHistoryBill) {
      return;
    }

    setDeliveryLoading(true);

    const deliveries = await fetchBillDeliveries(selectedHistoryBill.id);

    setSelectedDeliveries(deliveries);
    setDeliveryLoading(false);
  };

  // ==========================================
  // FETCH PRODUCTS
  // ==========================================

  const fetchProducts = async () => {
    try {
      setLoading(true);

      const response = await API.get("/products/");

      setProducts(response.data);
    } catch (err) {
      console.error("Product Loading Error:", err);
      setError("Failed to load products.");
    } finally {
      setLoading(false);
    }
  };

  // ==========================================
  // ADD PRODUCT TO CART
  // ==========================================

  const addProduct = () => {
    setError("");
    setSuccess("");

    if (!selectedProduct) {
      setError("Please select a product.");
      return;
    }

    const product = products.find((item) => item.id === selectedProduct);

    if (!product) {
      setError("Product not found.");
      return;
    }

    const qty = Number(quantity);

    if (!Number.isInteger(qty) || qty <= 0) {
      setError("Enter a valid quantity.");
      return;
    }

    if (product.stock < qty) {
      setError(`Only ${product.stock} units available.`);
      return;
    }

    const existingItem = cart.find((item) => item.product_id === product.id);

    const existingQuantity = existingItem ? existingItem.quantity : 0;

    if (existingQuantity + qty > product.stock) {
      setError(
        `Only ${product.stock} units available for ${product.product_name}.`,
      );
      return;
    }

    if (existingItem) {
      setCart((previous) =>
        previous.map((item) =>
          item.product_id === product.id
            ? {
                ...item,
                quantity: item.quantity + qty,
              }
            : item,
        ),
      );
    } else {
      setCart((previous) => [
        ...previous,
        {
          product_id: product.id,
          product_name: product.product_name,
          unit_price: Number(product.price),
          quantity: qty,
          stock: product.stock,
        },
      ]);
    }

    setSelectedProduct("");
    setQuantity(1);
  };

  // ==========================================
  // REMOVE PRODUCT
  // ==========================================

  const removeProduct = (productId) => {
    setCart((previous) =>
      previous.filter((item) => item.product_id !== productId),
    );
  };

  // ==========================================
  // UPDATE PRODUCT QUANTITY
  // ==========================================

  const updateQuantity = (productId, newQuantity) => {
    const qty = Number(newQuantity);

    if (!Number.isInteger(qty) || qty <= 0) {
      return;
    }

    setCart((previous) =>
      previous.map((item) =>
        item.product_id === productId && qty <= item.stock
          ? {
              ...item,
              quantity: qty,
            }
          : item,
      ),
    );
  };

  // ==========================================
  // BILL CALCULATIONS
  // ==========================================

  const subtotal = cart.reduce(
    (total, item) => total + item.unit_price * item.quantity,
    0,
  );

  const safeDiscount = Math.min(Math.max(Number(discount) || 0, 0), subtotal);

  const totalAmount = Math.max(subtotal - safeDiscount, 0);

  // ==========================================
  // GENERATE BILL
  // ==========================================

  const generateBill = async () => {
    setError("");
    setSuccess("");
    setWhatsappMessage("");

    if (cart.length === 0) {
      setError("Please add at least one product.");
      return;
    }

    if (Number(discount) < 0 || Number(discount) > subtotal) {
      setError("Invalid discount amount.");
      return;
    }

    try {
      setGenerating(true);

      const billData = {
        customer_name: customerName.trim() || null,
        customer_phone: customerPhone.trim() || null,
        items: cart.map((item) => ({
          product_id: item.product_id,
          quantity: item.quantity,
        })),
        discount: Number(discount) || 0,
      };

      const response = await API.post("/billing/", billData);

      setGeneratedBill(response.data.bill);

      setSuccess("Bill generated successfully!");

      setCart([]);
      setCustomerName("");
      setCustomerPhone("");
      setDiscount(0);

      await fetchProducts();
      await fetchBills();
    } catch (err) {
      console.error("Bill Generation Error:", err);

      setError(
        err.response?.data?.detail ||
          "Failed to generate bill. Please try again.",
      );
    } finally {
      setGenerating(false);
    }
  };

  // ==========================================
  // NEW BILL
  // ==========================================

  const handleNewBill = () => {
    setGeneratedBill(null);
    setSuccess("");
    setError("");
    setWhatsappMessage("");
  };

  // ==========================================
  // PRINT INVOICE
  // ==========================================

  const handlePrint = () => {
    window.print();
  };

  // ==========================================
  // FORMAT DATE
  // ==========================================

  const formatDate = (date) => {
    if (!date) {
      return "Not available";
    }

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return "Not available";
    }

    return parsedDate.toLocaleString("en-IN");
  };

  // ==========================================
  // BILLING PAGE UI
  // ==========================================

  return (
    <div className="billing-page">
      {!generatedBill ? (
        <>
          {/* PAGE HEADER */}

          <div className="billing-header">
            <div>
              <h1>Billing Management</h1>
              <p>Create customer invoices and manage payments.</p>
            </div>

            <button
              className="billing-refresh-btn"
              onClick={fetchProducts}
              disabled={loading}
            >
              <RefreshCw size={17} />
              Refresh Products
            </button>
          </div>

          {error && (
            <div className="billing-alert billing-error">
              <AlertCircle size={18} />
              {error}
            </div>
          )}

          {success && (
            <div className="billing-alert billing-success">
              <CheckCircle size={18} />
              {success}
            </div>
          )}

          {/* BILLING FORM */}

          <div className="billing-layout">
            <div className="billing-left">
              {/* CUSTOMER INFORMATION */}

              <div className="billing-card">
                <h3>Customer Information</h3>

                <div className="billing-form-grid">
                  <div className="billing-field">
                    <label>Customer Name</label>

                    <input
                      type="text"
                      placeholder="Enter customer name"
                      value={customerName}
                      onChange={(e) => setCustomerName(e.target.value)}
                    />
                  </div>

                  <div className="billing-field">
                    <label>Phone Number</label>

                    <input
                      type="tel"
                      placeholder="Enter phone number"
                      value={customerPhone}
                      onChange={(e) => setCustomerPhone(e.target.value)}
                    />
                  </div>
                </div>
              </div>

              {/* ADD PRODUCTS */}

              <div className="billing-card">
                <h3>Add Products</h3>

                <div className="billing-add-product">
                  <div className="billing-field">
                    <label>Select Product</label>

                    <select
                      value={selectedProduct}
                      onChange={(e) => setSelectedProduct(e.target.value)}
                    >
                      <option value="">Choose product</option>

                      {products
                        .filter((product) => product.stock > 0)
                        .map((product) => (
                          <option key={product.id} value={product.id}>
                            {product.product_name} - ₹{product.price} (Stock:{" "}
                            {product.stock})
                          </option>
                        ))}
                    </select>
                  </div>

                  <div className="billing-field">
                    <label>Quantity</label>

                    <input
                      type="number"
                      min="1"
                      value={quantity}
                      onChange={(e) => setQuantity(e.target.value)}
                    />
                  </div>

                  <button className="billing-add-btn" onClick={addProduct}>
                    <Plus size={18} />
                    Add
                  </button>
                </div>
              </div>

              {/* CART */}

              <div className="billing-card">
                <div className="billing-cart-header">
                  <h3>Bill Items</h3>
                  <span>{cart.length} Products</span>
                </div>

                {cart.length === 0 ? (
                  <div className="billing-empty">
                    <ShoppingCart size={38} />
                    <p>No products added yet.</p>
                  </div>
                ) : (
                  <div className="billing-table-wrapper">
                    <table className="billing-table">
                      <thead>
                        <tr>
                          <th>Product</th>
                          <th>Price</th>
                          <th>Quantity</th>
                          <th>Total</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>
                        {cart.map((item) => (
                          <tr key={item.product_id}>
                            <td>{item.product_name}</td>

                            <td>₹{item.unit_price.toFixed(2)}</td>

                            <td>
                              <input
                                className="billing-quantity-input"
                                type="number"
                                min="1"
                                max={item.stock}
                                value={item.quantity}
                                onChange={(e) =>
                                  updateQuantity(
                                    item.product_id,
                                    e.target.value,
                                  )
                                }
                              />
                            </td>

                            <td>
                              ₹{(item.unit_price * item.quantity).toFixed(2)}
                            </td>

                            <td>
                              <button
                                className="billing-delete-btn"
                                onClick={() => removeProduct(item.product_id)}
                              >
                                <Trash2 size={17} />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>

            {/* BILL SUMMARY */}

            <div className="billing-right">
              <div className="billing-card billing-summary">
                <div className="billing-summary-title">
                  <FileText size={20} />
                  <h3>Bill Summary</h3>
                </div>

                <div className="billing-summary-row">
                  <span>Subtotal</span>
                  <strong>₹{subtotal.toFixed(2)}</strong>
                </div>

                <div className="billing-field billing-discount">
                  <label>Discount (₹)</label>

                  <input
                    type="number"
                    min="0"
                    max={subtotal}
                    value={discount}
                    onChange={(e) => setDiscount(e.target.value)}
                  />
                </div>

                <div className="billing-summary-row billing-total">
                  <span>Grand Total</span>
                  <strong>₹{totalAmount.toFixed(2)}</strong>
                </div>

                <button
                  className="billing-generate-btn"
                  onClick={generateBill}
                  disabled={generating || cart.length === 0}
                >
                  <FileText size={18} />

                  {generating ? "Generating..." : "Generate Bill"}
                </button>
              </div>
            </div>
          </div>

          {/* BILLING HISTORY */}

          <div className="billing-card billing-history">
            <div className="billing-history-header">
              <div>
                <h3>
                  <History size={19} />
                  Billing History
                </h3>

                <p>View invoices and track WhatsApp delivery.</p>
              </div>

              <button onClick={fetchBills} disabled={historyLoading}>
                <RefreshCw size={16} />
                Refresh
              </button>
            </div>

            {/* SEARCH */}

            <div className="billing-history-search">
              <Search size={18} />

              <input
                type="text"
                placeholder="Search by bill number, customer name or phone"
                value={searchBill}
                onChange={(e) => setSearchBill(e.target.value)}
              />
            </div>

            {/* STATISTICS */}

            <div className="billing-history-stats">
              <div>
                <span>Total Bills</span>
                <strong>{bills.length}</strong>
              </div>

              <div>
                <span>Total Revenue</span>

                <strong>
                  ₹
                  {bills
                    .reduce(
                      (total, bill) => total + Number(bill.total_amount || 0),
                      0,
                    )
                    .toFixed(2)}
                </strong>
              </div>
            </div>

            {/* HISTORY TABLE */}

            {historyLoading ? (
              <p className="billing-history-message">Loading bills...</p>
            ) : filteredBills.length === 0 ? (
              <p className="billing-history-message">No bills found.</p>
            ) : (
              <div className="billing-table-wrapper">
                <table className="billing-table billing-history-table">
                  <thead>
                    <tr>
                      <th>Bill Number</th>
                      <th>Customer</th>
                      <th>Date</th>
                      <th>Total</th>
                      <th>WhatsApp Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filteredBills.map((bill) => {
                      const latestDelivery = getLatestDelivery(bill.id);

                      return (
                        <tr key={bill.id}>
                          <td>{bill.bill_number}</td>

                          <td>{bill.customer_name || "Walk-in Customer"}</td>

                          <td>
                            {new Date(bill.created_at).toLocaleDateString(
                              "en-IN",
                            )}
                          </td>

                          <td>₹{Number(bill.total_amount).toFixed(2)}</td>

                          <td>
                            {latestDelivery ? (
                              <span
                                className={getStatusClass(
                                  latestDelivery.status,
                                )}
                              >
                                {getStatusLabel(latestDelivery.status)}
                              </span>
                            ) : (
                              <span className="billing-status billing-status-not-sent">
                                Not Sent
                              </span>
                            )}
                          </td>

                          <td>
                            <div className="billing-action-buttons">
                              <button
                                className="billing-view-btn"
                                onClick={() => openInvoiceDetails(bill)}
                              >
                                <Eye size={16} />
                                View
                              </button>

                              <button
                                className="billing-download-btn"
                                onClick={() => downloadInvoicePDF(bill)}
                              >
                                <FileText size={16} />
                                PDF
                              </button>

                              {bill.customer_phone && (
                                <button
                                  className="billing-whatsapp-btn billing-small-whatsapp-btn"
                                  onClick={() => handleSendWhatsapp(bill)}
                                  disabled={sendingBillId === bill.id}
                                >
                                  <MessageCircle size={15} />

                                  {sendingBillId === bill.id
                                    ? "Sending..."
                                    : "Resend"}
                                </button>
                              )}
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

          {/* INVOICE DETAILS AND DELIVERY HISTORY MODAL */}

          {selectedHistoryBill && (
            <div className="billing-modal-overlay">
              <div className="billing-history-modal billing-delivery-modal">
                <div className="billing-modal-header">
                  <div>
                    <h3>Invoice Details</h3>
                    <p>{selectedHistoryBill.bill_number}</p>
                  </div>

                  <button
                    onClick={() => {
                      setSelectedHistoryBill(null);
                      setSelectedDeliveries([]);
                    }}
                  >
                    <X size={20} />
                  </button>
                </div>

                {/* INVOICE INFORMATION */}

                <div className="billing-modal-info">
                  <p>
                    <strong>Bill Number:</strong>{" "}
                    {selectedHistoryBill.bill_number}
                  </p>

                  <p>
                    <strong>Customer:</strong>{" "}
                    {selectedHistoryBill.customer_name || "Walk-in Customer"}
                  </p>

                  <p>
                    <strong>Phone:</strong>{" "}
                    {selectedHistoryBill.customer_phone || "Not provided"}
                  </p>

                  <p>
                    <strong>Date:</strong>{" "}
                    {formatDate(selectedHistoryBill.created_at)}
                  </p>
                </div>

                {/* ITEMS */}

                <div className="billing-table-wrapper">
                  <table className="billing-table">
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>Price</th>
                        <th>Qty</th>
                        <th>Total</th>
                      </tr>
                    </thead>

                    <tbody>
                      {selectedHistoryBill.items.map((item, index) => (
                        <tr key={index}>
                          <td>{item.product_name}</td>

                          <td>₹{Number(item.unit_price).toFixed(2)}</td>

                          <td>{item.quantity}</td>

                          <td>₹{Number(item.total_price).toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* TOTAL */}

                <div className="billing-modal-total">
                  <p>
                    Subtotal: ₹{Number(selectedHistoryBill.subtotal).toFixed(2)}
                  </p>

                  <p>
                    Discount: ₹{Number(selectedHistoryBill.discount).toFixed(2)}
                  </p>

                  <h3>
                    Grand Total: ₹
                    {Number(selectedHistoryBill.total_amount).toFixed(2)}
                  </h3>
                </div>

                {/* WHATSAPP DELIVERY HISTORY */}

                <div className="billing-delivery-section">
                  <div className="billing-delivery-header">
                    <div>
                      <h3>
                        <MessageCircle size={18} />
                        WhatsApp Delivery History
                      </h3>

                      <p>Track invoice delivery attempts.</p>
                    </div>

                    <button
                      onClick={refreshDeliveryHistory}
                      disabled={deliveryLoading}
                      className="billing-delivery-refresh"
                    >
                      <RefreshCw size={15} />
                      Refresh
                    </button>
                  </div>

                  {deliveryLoading ? (
                    <p className="billing-history-message">
                      Loading delivery history...
                    </p>
                  ) : selectedDeliveries.length === 0 ? (
                    <div className="billing-no-deliveries">
                      <MessageCircle size={30} />

                      <p>No WhatsApp delivery attempts found.</p>
                    </div>
                  ) : (
                    <div className="billing-delivery-list">
                      {selectedDeliveries.map((delivery, index) => (
                        <div
                          className="billing-delivery-item"
                          key={delivery.id || delivery.message_sid || index}
                        >
                          <div className="billing-delivery-item-top">
                            <div>
                              <strong>
                                Delivery Attempt{" "}
                                {selectedDeliveries.length - index}
                              </strong>

                              <span>{formatDate(delivery.created_at)}</span>
                            </div>

                            <span className={getStatusClass(delivery.status)}>
                              {getStatusLabel(delivery.status)}
                            </span>
                          </div>

                          <div className="billing-delivery-meta">
                            <p>
                              <strong>Phone:</strong>{" "}
                              {delivery.customer_phone || "Not available"}
                            </p>

                            <p>
                              <strong>Message SID:</strong>{" "}
                              {delivery.message_sid || "Not available"}
                            </p>

                            {delivery.error_code && (
                              <p className="billing-delivery-error">
                                <strong>Error Code:</strong>{" "}
                                {delivery.error_code}
                              </p>
                            )}

                            {delivery.error_message && (
                              <p className="billing-delivery-error">
                                {delivery.error_message}
                              </p>
                            )}
                          </div>

                          {/* STATUS TIMELINE */}

                          {delivery.status_history?.length > 0 && (
                            <div className="billing-status-timeline">
                              <strong>Status Updates</strong>

                              {delivery.status_history.map(
                                (history, historyIndex) => (
                                  <div
                                    className="billing-timeline-row"
                                    key={historyIndex}
                                  >
                                    <span className="billing-timeline-dot" />

                                    <div>
                                      <span>
                                        {getStatusLabel(history.status)}
                                      </span>

                                      <small>
                                        {formatDate(history.timestamp)}
                                      </small>
                                    </div>
                                  </div>
                                ),
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* MODAL ACTIONS */}

                <div className="billing-action-buttons billing-modal-actions">
                  <button
                    className="billing-print-btn"
                    onClick={() => {
                      setGeneratedBill(selectedHistoryBill);
                      setSelectedHistoryBill(null);
                    }}
                  >
                    <Printer size={17} />
                    Print Invoice
                  </button>

                  <button
                    className="billing-download-btn"
                    onClick={() => downloadInvoicePDF(selectedHistoryBill)}
                  >
                    <FileText size={17} />
                    Download PDF
                  </button>

                  {selectedHistoryBill.customer_phone && (
                    <button
                      className="billing-whatsapp-btn"
                      onClick={() => handleSendWhatsapp(selectedHistoryBill)}
                      disabled={sendingBillId === selectedHistoryBill.id}
                    >
                      <MessageCircle size={17} />

                      {sendingBillId === selectedHistoryBill.id
                        ? "Sending..."
                        : "Resend WhatsApp"}
                    </button>
                  )}
                </div>

                {whatsappMessage && (
                  <div className="billing-alert billing-success">
                    <CheckCircle size={17} />
                    {whatsappMessage}
                  </div>
                )}

                {error && (
                  <div className="billing-alert billing-error">{error}</div>
                )}
              </div>
            </div>
          )}
        </>
      ) : (
        /* GENERATED INVOICE SCREEN */

        <div className="billing-result">
          <div className="billing-result-actions">
            <div>
              <h2>Bill Generated Successfully!</h2>
              <p>Your invoice is ready to print.</p>
            </div>

            <div>
              <button className="billing-new-btn" onClick={handleNewBill}>
                <Plus size={17} />
                New Bill
              </button>

              <div className="billing-action-buttons">
                <button className="billing-print-btn" onClick={handlePrint}>
                  <Printer size={17} />
                  Print Invoice
                </button>

                <button
                  className="billing-download-btn"
                  onClick={() => downloadInvoicePDF(generatedBill)}
                >
                  <FileText size={17} />
                  Download PDF
                </button>

                <button
                  className="billing-whatsapp-btn"
                  onClick={() => handleSendWhatsapp(generatedBill)}
                  disabled={
                    sendingBillId === generatedBill.id ||
                    !generatedBill.customer_phone
                  }
                >
                  <MessageCircle size={17} />

                  {sendingBillId === generatedBill.id
                    ? "Sending..."
                    : "Send WhatsApp"}
                </button>
              </div>

              {whatsappMessage && (
                <div className="billing-alert billing-success">
                  <CheckCircle size={18} />
                  {whatsappMessage}
                </div>
              )}

              {error && (
                <div className="billing-alert billing-error">{error}</div>
              )}
            </div>
          </div>

          {/* INVOICE PREVIEW */}

          <div className="invoice-container">
            <div className="invoice-header">
              <div>
                <h1>SHOPKEEPER</h1>
                <p>Sales & Inventory Management</p>
              </div>

              <div className="invoice-title">
                <h2>INVOICE</h2>
                <span>{generatedBill.bill_number}</span>
              </div>
            </div>

            <hr />

            <div className="invoice-details">
              <div>
                <h4>BILL TO</h4>

                <p>{generatedBill.customer_name || "Walk-in Customer"}</p>

                <p>{generatedBill.customer_phone || "Not provided"}</p>
              </div>

              <div className="invoice-date">
                <h4>INVOICE DATE</h4>

                <p>{formatDate(generatedBill.created_at)}</p>
              </div>
            </div>

            <table className="invoice-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Product</th>
                  <th>Price</th>
                  <th>Quantity</th>
                  <th>Amount</th>
                </tr>
              </thead>

              <tbody>
                {generatedBill.items.map((item, index) => (
                  <tr key={index}>
                    <td>{index + 1}</td>
                    <td>{item.product_name}</td>

                    <td>₹{Number(item.unit_price).toFixed(2)}</td>

                    <td>{item.quantity}</td>

                    <td>₹{Number(item.total_price).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="invoice-total-section">
              <div>
                <span>Subtotal</span>

                <strong>₹{Number(generatedBill.subtotal).toFixed(2)}</strong>
              </div>

              <div>
                <span>Discount</span>

                <strong>₹{Number(generatedBill.discount).toFixed(2)}</strong>
              </div>

              <div className="invoice-grand-total">
                <span>Grand Total</span>

                <strong>
                  ₹{Number(generatedBill.total_amount).toFixed(2)}
                </strong>
              </div>
            </div>

            <div className="invoice-footer">
              <h3>Thank You!</h3>
              <p>Thank you for shopping with us.</p>
              <p>This is a computer-generated invoice.</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Billing;
