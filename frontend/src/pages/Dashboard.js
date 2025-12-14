import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { getAuthToken, logout } from '../utils/auth';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { Label } from '../components/ui/label';
import { Candy, Search, LogOut, ShoppingCart, Package } from 'lucide-react';
import { toast } from 'sonner';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const Dashboard = () => {
  const [sweets, setSweets] = useState([]);
  const [filteredSweets, setFilteredSweets] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [purchaseQuantity, setPurchaseQuantity] = useState({});
  const navigate = useNavigate();

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      navigate('/login');
      return;
    }
    fetchSweets();
  }, [navigate]);

  useEffect(() => {
    if (searchQuery) {
      const filtered = sweets.filter(
        (sweet) =>
          sweet.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
          sweet.category.toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredSweets(filtered);
    } else {
      setFilteredSweets(sweets);
    }
  }, [searchQuery, sweets]);

  const fetchSweets = async () => {
    try {
      const response = await axios.get(`${API}/sweets`);
      setSweets(response.data);
      setFilteredSweets(response.data);
    } catch (error) {
      toast.error('Failed to fetch sweets');
    } finally {
      setLoading(false);
    }
  };

  const handlePurchase = async (sweetId) => {
    const quantity = purchaseQuantity[sweetId] || 1;
    try {
      await axios.post(`${API}/sweets/${sweetId}/purchase`, { quantity });
      toast.success('Purchase successful!');
      fetchSweets();
      setPurchaseQuantity({ ...purchaseQuantity, [sweetId]: 1 });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Purchase failed');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-pink-50 via-purple-50 to-indigo-50" data-testid="dashboard-page">
      <nav className="bg-white shadow-md border-b-2 border-purple-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <div className="bg-gradient-to-br from-pink-500 to-purple-600 p-2 rounded-lg">
                <Candy className="h-6 w-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-pink-600 to-purple-600 bg-clip-text text-transparent">
                Sweet Shop
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <Button
                onClick={() => navigate('/admin')}
                variant="outline"
                className="border-purple-300 text-purple-600 hover:bg-purple-50"
                data-testid="admin-dashboard-button"
              >
                <Package className="h-4 w-4 mr-2" />
                Admin Panel
              </Button>
              <Button
                onClick={logout}
                variant="outline"
                className="border-pink-300 text-pink-600 hover:bg-pink-50"
                data-testid="logout-button"
              >
                <LogOut className="h-4 w-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <Input
              type="text"
              placeholder="Search sweets by name or category..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 py-6 text-lg shadow-lg border-2 border-purple-100 focus:border-purple-300 rounded-xl"
              data-testid="search-input"
            />
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          </div>
        ) : filteredSweets.length === 0 ? (
          <Card className="text-center py-12 shadow-xl" data-testid="no-sweets-message">
            <CardContent>
              <Candy className="h-16 w-16 text-gray-300 mx-auto mb-4" />
              <p className="text-xl text-gray-500">No sweets found</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="sweets-grid">
            {filteredSweets.map((sweet) => (
              <Card key={sweet.id} className="hover:shadow-2xl transition-all duration-300 hover:-translate-y-1 border-2 border-purple-50" data-testid={`sweet-card-${sweet.id}`}>
                <CardHeader>
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <CardTitle className="text-xl mb-2" data-testid={`sweet-name-${sweet.id}`}>{sweet.name}</CardTitle>
                      <Badge variant="secondary" className="bg-purple-100 text-purple-700" data-testid={`sweet-category-${sweet.id}`}>
                        {sweet.category}
                      </Badge>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-pink-600" data-testid={`sweet-price-${sweet.id}`}>${sweet.price.toFixed(2)}</div>
                      <div className={`text-sm font-medium ${
                        sweet.quantity === 0
                          ? 'text-red-600'
                          : sweet.quantity < 10
                          ? 'text-orange-600'
                          : 'text-green-600'
                      }`} data-testid={`sweet-quantity-${sweet.id}`}>
                        {sweet.quantity === 0 ? 'Out of Stock' : `${sweet.quantity} in stock`}
                      </div>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex space-x-2">
                    <Input
                      type="number"
                      min="1"
                      max={sweet.quantity}
                      value={purchaseQuantity[sweet.id] || 1}
                      onChange={(e) =>
                        setPurchaseQuantity({
                          ...purchaseQuantity,
                          [sweet.id]: parseInt(e.target.value) || 1,
                        })
                      }
                      disabled={sweet.quantity === 0}
                      className="w-20 text-center"
                      data-testid={`purchase-quantity-input-${sweet.id}`}
                    />
                    <Button
                      onClick={() => handlePurchase(sweet.id)}
                      disabled={sweet.quantity === 0}
                      className="flex-1 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 text-white font-semibold shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                      data-testid={`purchase-button-${sweet.id}`}
                    >
                      <ShoppingCart className="h-4 w-4 mr-2" />
                      Purchase
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default Dashboard;
