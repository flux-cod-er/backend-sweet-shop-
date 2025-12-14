import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { jwtDecode } from 'jwt-decode';
import { getAuthToken, logout } from '../utils/auth';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '../components/ui/dialog';
import { Candy, Plus, Edit, Trash2, Package, LogOut, Home } from 'lucide-react';
import { toast } from 'sonner';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const AdminDashboard = () => {
  const [sweets, setSweets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingSweet, setEditingSweet] = useState(null);
  const [formData, setFormData] = useState({ name: '', category: '', price: '', quantity: '' });
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      navigate('/login');
      return;
    }

    try {
      const decoded = jwtDecode(token);
      // Note: The token doesn't store is_admin, so we'll just proceed and let the API handle authorization
      fetchSweets();
    } catch (error) {
      navigate('/login');
    }
  }, [navigate]);

  const fetchSweets = async () => {
    try {
      const response = await axios.get(`${API}/sweets`);
      setSweets(response.data);
    } catch (error) {
      toast.error('Failed to fetch sweets');
    } finally {
      setLoading(false);
    }
  };

  const handleAddSweet = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/sweets`, {
        name: formData.name,
        category: formData.category,
        price: parseFloat(formData.price),
        quantity: parseInt(formData.quantity),
      });
      toast.success('Sweet added successfully!');
      setShowAddDialog(false);
      setFormData({ name: '', category: '', price: '', quantity: '' });
      fetchSweets();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add sweet');
    }
  };

  const handleEditSweet = async (e) => {
    e.preventDefault();
    try {
      await axios.put(`${API}/sweets/${editingSweet.id}`, {
        name: formData.name,
        category: formData.category,
        price: parseFloat(formData.price),
        quantity: parseInt(formData.quantity),
      });
      toast.success('Sweet updated successfully!');
      setShowEditDialog(false);
      setEditingSweet(null);
      setFormData({ name: '', category: '', price: '', quantity: '' });
      fetchSweets();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update sweet');
    }
  };

  const handleDeleteSweet = async (sweetId) => {
    if (!window.confirm('Are you sure you want to delete this sweet?')) return;

    try {
      await axios.delete(`${API}/sweets/${sweetId}`);
      toast.success('Sweet deleted successfully!');
      fetchSweets();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to delete sweet. Make sure you have admin permissions.');
    }
  };

  const handleRestock = async (sweetId) => {
    const quantity = prompt('Enter quantity to add:');
    if (!quantity || isNaN(quantity) || parseInt(quantity) <= 0) return;

    try {
      await axios.post(`${API}/sweets/${sweetId}/restock`, {
        quantity: parseInt(quantity),
      });
      toast.success('Restocked successfully!');
      fetchSweets();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to restock. Make sure you have admin permissions.');
    }
  };

  const openEditDialog = (sweet) => {
    setEditingSweet(sweet);
    setFormData({
      name: sweet.name,
      category: sweet.category,
      price: sweet.price,
      quantity: sweet.quantity,
    });
    setShowEditDialog(true);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-pink-50 via-purple-50 to-indigo-50" data-testid="admin-dashboard-page">
      <nav className="bg-white shadow-md border-b-2 border-purple-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <div className="bg-gradient-to-br from-pink-500 to-purple-600 p-2 rounded-lg">
                <Package className="h-6 w-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-pink-600 to-purple-600 bg-clip-text text-transparent">
                Admin Panel
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button
                onClick={() => navigate('/dashboard')}
                variant="outline"
                className="border-purple-300 text-purple-600 hover:bg-purple-50"
                data-testid="user-dashboard-button"
              >
                <Home className="h-4 w-4 mr-2" />
                User Dashboard
              </Button>
              <Button
                onClick={logout}
                variant="outline"
                className="border-pink-300 text-pink-600 hover:bg-pink-50"
                data-testid="admin-logout-button"
              >
                <LogOut className="h-4 w-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-3xl font-bold text-gray-800">Manage Sweets</h2>
          <Dialog open={showAddDialog} onOpenChange={setShowAddDialog}>
            <DialogTrigger asChild>
              <Button
                className="bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 text-white font-semibold shadow-lg"
                data-testid="add-sweet-button"
              >
                <Plus className="h-4 w-4 mr-2" />
                Add Sweet
              </Button>
            </DialogTrigger>
            <DialogContent data-testid="add-sweet-dialog">
              <DialogHeader>
                <DialogTitle>Add New Sweet</DialogTitle>
                <DialogDescription>Add a new sweet to your inventory</DialogDescription>
              </DialogHeader>
              <form onSubmit={handleAddSweet} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="name">Name</Label>
                  <Input
                    id="name"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    required
                    data-testid="add-sweet-name-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="category">Category</Label>
                  <Input
                    id="category"
                    value={formData.category}
                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                    required
                    data-testid="add-sweet-category-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="price">Price ($)</Label>
                  <Input
                    id="price"
                    type="number"
                    step="0.01"
                    min="0.01"
                    value={formData.price}
                    onChange={(e) => setFormData({ ...formData, price: e.target.value })}
                    required
                    data-testid="add-sweet-price-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="quantity">Quantity</Label>
                  <Input
                    id="quantity"
                    type="number"
                    min="0"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: e.target.value })}
                    required
                    data-testid="add-sweet-quantity-input"
                  />
                </div>
                <DialogFooter>
                  <Button type="submit" className="bg-gradient-to-r from-pink-500 to-purple-600" data-testid="add-sweet-submit-button">
                    Add Sweet
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          </div>
        ) : sweets.length === 0 ? (
          <Card className="text-center py-12 shadow-xl">
            <CardContent>
              <Candy className="h-16 w-16 text-gray-300 mx-auto mb-4" />
              <p className="text-xl text-gray-500">No sweets in inventory</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4" data-testid="admin-sweets-list">
            {sweets.map((sweet) => (
              <Card key={sweet.id} className="hover:shadow-xl transition-shadow" data-testid={`admin-sweet-card-${sweet.id}`}>
                <CardHeader>
                  <div className="flex justify-between items-center">
                    <div className="flex-1">
                      <CardTitle className="text-xl" data-testid={`admin-sweet-name-${sweet.id}`}>{sweet.name}</CardTitle>
                      <p className="text-sm text-gray-500" data-testid={`admin-sweet-category-${sweet.id}`}>{sweet.category}</p>
                    </div>
                    <div className="text-right mr-4">
                      <div className="text-2xl font-bold text-pink-600" data-testid={`admin-sweet-price-${sweet.id}`}>${sweet.price.toFixed(2)}</div>
                      <div className="text-sm text-gray-600" data-testid={`admin-sweet-quantity-${sweet.id}`}>Stock: {sweet.quantity}</div>
                    </div>
                    <div className="flex space-x-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleRestock(sweet.id)}
                        className="border-green-300 text-green-600 hover:bg-green-50"
                        data-testid={`restock-button-${sweet.id}`}
                      >
                        <Package className="h-4 w-4 mr-1" />
                        Restock
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => openEditDialog(sweet)}
                        className="border-blue-300 text-blue-600 hover:bg-blue-50"
                        data-testid={`edit-button-${sweet.id}`}
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDeleteSweet(sweet.id)}
                        className="border-red-300 text-red-600 hover:bg-red-50"
                        data-testid={`delete-button-${sweet.id}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardHeader>
              </Card>
            ))}
          </div>
        )}
      </main>

      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent data-testid="edit-sweet-dialog">
          <DialogHeader>
            <DialogTitle>Edit Sweet</DialogTitle>
            <DialogDescription>Update sweet details</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleEditSweet} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="edit-name">Name</Label>
              <Input
                id="edit-name"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                required
                data-testid="edit-sweet-name-input"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-category">Category</Label>
              <Input
                id="edit-category"
                value={formData.category}
                onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                required
                data-testid="edit-sweet-category-input"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-price">Price ($)</Label>
              <Input
                id="edit-price"
                type="number"
                step="0.01"
                min="0.01"
                value={formData.price}
                onChange={(e) => setFormData({ ...formData, price: e.target.value })}
                required
                data-testid="edit-sweet-price-input"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-quantity">Quantity</Label>
              <Input
                id="edit-quantity"
                type="number"
                min="0"
                value={formData.quantity}
                onChange={(e) => setFormData({ ...formData, quantity: e.target.value })}
                required
                data-testid="edit-sweet-quantity-input"
              />
            </div>
            <DialogFooter>
              <Button type="submit" className="bg-gradient-to-r from-pink-500 to-purple-600" data-testid="edit-sweet-submit-button">
                Update Sweet
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
