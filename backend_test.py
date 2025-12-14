import requests
import sys
import json
from datetime import datetime

class SweetShopAPITester:
    def __init__(self, base_url="https://sweet-manager-6.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.user_token = None
        self.admin_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_sweet_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, token=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                if data:
                    response = requests.post(url, json=data, headers=headers, params=params)
                else:
                    response = requests.post(url, headers=headers, params=params)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json() if response.text else {}
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    print(f"   Response: {response.json()}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_user_registration(self):
        """Test user registration"""
        test_user_data = {
            "name": "Test User",
            "email": f"test_{datetime.now().strftime('%H%M%S')}@example.com",
            "password": "testpass123"
        }
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            201,
            data=test_user_data
        )
        
        if success:
            self.test_user_email = test_user_data["email"]
            self.test_user_password = test_user_data["password"]
            return True
        return False

    def test_user_login(self):
        """Test user login and get token"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            params={"email": self.test_user_email, "password": self.test_user_password}
        )
        
        if success and 'access_token' in response:
            self.user_token = response['access_token']
            print(f"   User token obtained: {self.user_token[:20]}...")
            return True
        return False

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            params={"email": "admin@shop.com", "password": "admin123"}
        )
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            print(f"   Admin token obtained: {self.admin_token[:20]}...")
            return True
        return False

    def test_get_current_user(self):
        """Test getting current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            token=self.user_token
        )
        return success

    def test_create_sweet(self):
        """Test creating a new sweet"""
        sweet_data = {
            "name": f"Test Sweet {datetime.now().strftime('%H%M%S')}",
            "category": "Test Category",
            "price": 2.99,
            "quantity": 50
        }
        
        success, response = self.run_test(
            "Create Sweet",
            "POST",
            "sweets",
            201,
            data=sweet_data,
            token=self.user_token
        )
        
        if success and 'id' in response:
            self.created_sweet_id = response['id']
            print(f"   Created sweet ID: {self.created_sweet_id}")
            return True
        return False

    def test_get_all_sweets(self):
        """Test getting all sweets"""
        success, response = self.run_test(
            "Get All Sweets",
            "GET",
            "sweets",
            200,
            token=self.user_token
        )
        
        if success:
            print(f"   Found {len(response)} sweets")
        return success

    def test_get_sweet_by_id(self):
        """Test getting a specific sweet by ID"""
        if not self.created_sweet_id:
            print("❌ No sweet ID available for testing")
            return False
            
        success, response = self.run_test(
            "Get Sweet by ID",
            "GET",
            f"sweets/{self.created_sweet_id}",
            200,
            token=self.user_token
        )
        return success

    def test_search_sweets(self):
        """Test searching sweets"""
        # Test search by name
        success1, _ = self.run_test(
            "Search Sweets by Name",
            "GET",
            "sweets/search",
            200,
            token=self.user_token,
            params={"name": "Test"}
        )
        
        # Test search by category
        success2, _ = self.run_test(
            "Search Sweets by Category",
            "GET",
            "sweets/search",
            200,
            token=self.user_token,
            params={"category": "Test"}
        )
        
        # Test search by price range
        success3, _ = self.run_test(
            "Search Sweets by Price Range",
            "GET",
            "sweets/search",
            200,
            token=self.user_token,
            params={"min_price": 1.0, "max_price": 5.0}
        )
        
        return success1 and success2 and success3

    def test_update_sweet(self):
        """Test updating a sweet"""
        if not self.created_sweet_id:
            print("❌ No sweet ID available for testing")
            return False
            
        update_data = {
            "name": f"Updated Sweet {datetime.now().strftime('%H%M%S')}",
            "price": 3.99
        }
        
        success, response = self.run_test(
            "Update Sweet",
            "PUT",
            f"sweets/{self.created_sweet_id}",
            200,
            data=update_data,
            token=self.user_token
        )
        return success

    def test_purchase_sweet(self):
        """Test purchasing a sweet"""
        if not self.created_sweet_id:
            print("❌ No sweet ID available for testing")
            return False
            
        purchase_data = {"quantity": 5}
        
        success, response = self.run_test(
            "Purchase Sweet",
            "POST",
            f"sweets/{self.created_sweet_id}/purchase",
            200,
            data=purchase_data,
            token=self.user_token
        )
        
        if success:
            print(f"   Remaining quantity: {response.get('quantity', 'N/A')}")
        return success

    def test_restock_sweet_admin(self):
        """Test restocking a sweet (admin only)"""
        if not self.created_sweet_id or not self.admin_token:
            print("❌ No sweet ID or admin token available for testing")
            return False
            
        restock_data = {"quantity": 25}
        
        success, response = self.run_test(
            "Restock Sweet (Admin)",
            "POST",
            f"sweets/{self.created_sweet_id}/restock",
            200,
            data=restock_data,
            token=self.admin_token
        )
        
        if success:
            print(f"   New quantity after restock: {response.get('quantity', 'N/A')}")
        return success

    def test_restock_sweet_user_forbidden(self):
        """Test that regular users cannot restock (should fail)"""
        if not self.created_sweet_id or not self.user_token:
            print("❌ No sweet ID or user token available for testing")
            return False
            
        restock_data = {"quantity": 10}
        
        success, response = self.run_test(
            "Restock Sweet (User - Should Fail)",
            "POST",
            f"sweets/{self.created_sweet_id}/restock",
            403,  # Expecting forbidden
            data=restock_data,
            token=self.user_token
        )
        return success

    def test_delete_sweet_admin(self):
        """Test deleting a sweet (admin only)"""
        if not self.created_sweet_id or not self.admin_token:
            print("❌ No sweet ID or admin token available for testing")
            return False
            
        success, response = self.run_test(
            "Delete Sweet (Admin)",
            "DELETE",
            f"sweets/{self.created_sweet_id}",
            204,
            token=self.admin_token
        )
        return success

    def test_delete_sweet_user_forbidden(self):
        """Test that regular users cannot delete sweets (should fail)"""
        # First create another sweet for this test
        sweet_data = {
            "name": f"Delete Test Sweet {datetime.now().strftime('%H%M%S')}",
            "category": "Test",
            "price": 1.99,
            "quantity": 10
        }
        
        success, response = self.run_test(
            "Create Sweet for Delete Test",
            "POST",
            "sweets",
            201,
            data=sweet_data,
            token=self.user_token
        )
        
        if not success:
            return False
            
        test_sweet_id = response.get('id')
        
        success, response = self.run_test(
            "Delete Sweet (User - Should Fail)",
            "DELETE",
            f"sweets/{test_sweet_id}",
            403,  # Expecting forbidden
            token=self.user_token
        )
        return success

    def test_unauthorized_access(self):
        """Test accessing protected endpoints without token"""
        success, response = self.run_test(
            "Unauthorized Access (No Token)",
            "GET",
            "sweets",
            401  # Expecting unauthorized
        )
        return success

def main():
    print("🍭 Starting Sweet Shop API Tests...")
    tester = SweetShopAPITester()
    
    # Authentication Tests
    print("\n" + "="*50)
    print("AUTHENTICATION TESTS")
    print("="*50)
    
    if not tester.test_user_registration():
        print("❌ User registration failed, stopping tests")
        return 1
    
    if not tester.test_user_login():
        print("❌ User login failed, stopping tests")
        return 1
    
    if not tester.test_admin_login():
        print("❌ Admin login failed, continuing with limited tests")
    
    tester.test_get_current_user()
    tester.test_unauthorized_access()
    
    # Sweet Management Tests
    print("\n" + "="*50)
    print("SWEET MANAGEMENT TESTS")
    print("="*50)
    
    if not tester.test_create_sweet():
        print("❌ Sweet creation failed, stopping sweet tests")
        return 1
    
    tester.test_get_all_sweets()
    tester.test_get_sweet_by_id()
    tester.test_search_sweets()
    tester.test_update_sweet()
    
    # Inventory Tests
    print("\n" + "="*50)
    print("INVENTORY MANAGEMENT TESTS")
    print("="*50)
    
    tester.test_purchase_sweet()
    
    if tester.admin_token:
        tester.test_restock_sweet_admin()
        tester.test_restock_sweet_user_forbidden()
        tester.test_delete_sweet_user_forbidden()
        tester.test_delete_sweet_admin()
    else:
        print("⚠️ Skipping admin tests - no admin token available")
    
    # Print final results
    print("\n" + "="*50)
    print("TEST RESULTS")
    print("="*50)
    print(f"📊 Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    success_rate = (tester.tests_passed / tester.tests_run) * 100 if tester.tests_run > 0 else 0
    print(f"📈 Success rate: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("🎉 Backend API tests mostly successful!")
        return 0
    else:
        print("⚠️ Backend API has significant issues")
        return 1

if __name__ == "__main__":
    sys.exit(main())