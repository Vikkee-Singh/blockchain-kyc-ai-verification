import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Box } from '@mui/material';
import { useAppSelector } from './store/hooks';

// Layout components
import Layout from './components/Layout/Layout';
import PublicLayout from './components/Layout/PublicLayout';

// Auth components
import Login from './components/Auth/Login';
import Register from './components/Auth/Register';

// Dashboard components
import Dashboard from './components/Dashboard/Dashboard';

// Document components
import DocumentUpload from './components/Documents/DocumentUpload';
import DocumentList from './components/Documents/DocumentList';
import DocumentDetails from './components/Documents/DocumentDetails';

// Verification components
import VerificationList from './components/Verification/VerificationList';
import VerificationDetails from './components/Verification/VerificationDetails';

// Blockchain components
import BlockchainDashboard from './components/Blockchain/BlockchainDashboard';
import ConsentManager from './components/Consent/ConsentManager';

// Profile components
import Profile from './components/Profile/Profile';

// Admin components
import AdminDashboard from './components/Admin/AdminDashboard';
import UserManagement from './components/Admin/UserManagement';
import VerificationReview from './components/Admin/VerificationReview';
import SystemHealth from './components/Admin/SystemHealth';

// Protected Route component
const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const isAuthenticated = useAppSelector((state) => state.auth.isAuthenticated);
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  return <>{children}</>;
};

// Admin Route component
const AdminRoute = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated, user } = useAppSelector((state) => state.auth);
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  if (!user?.is_admin) {
    return <Navigate to="/dashboard" replace />;
  }
  
  return <>{children}</>;
};

// Public Route component (redirect if authenticated)
const PublicRoute = ({ children }: { children: React.ReactNode }) => {
  const isAuthenticated = useAppSelector((state) => state.auth.isAuthenticated);
  
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }
  
  return <>{children}</>;
};

const App = () => {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <Routes>
        {/* Public routes */}
        <Route
          path="/login"
          element={
            <PublicRoute>
              <PublicLayout>
                <Login />
              </PublicLayout>
            </PublicRoute>
          }
        />
        <Route
          path="/register"
          element={
            <PublicRoute>
              <PublicLayout>
                <Register />
              </PublicLayout>
            </PublicRoute>
          }
        />

        {/* Protected routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <Layout>
                <Dashboard />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/documents"
          element={
            <ProtectedRoute>
              <Layout>
                <DocumentList />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/documents/upload"
          element={
            <ProtectedRoute>
              <Layout>
                <DocumentUpload />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/documents/:id"
          element={
            <ProtectedRoute>
              <Layout>
                <DocumentDetails />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/verifications"
          element={
            <ProtectedRoute>
              <Layout>
                <VerificationList />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/verifications/:id"
          element={
            <ProtectedRoute>
              <Layout>
                <VerificationDetails />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/blockchain"
          element={
            <ProtectedRoute>
              <Layout>
                <BlockchainDashboard />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/consent"
          element={
            <ProtectedRoute>
              <Layout>
                <ConsentManager />
              </Layout>
            </ProtectedRoute>
          }
        />
        
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <Layout>
                <Profile />
              </Layout>
            </ProtectedRoute>
          }
        />

        {/* Admin routes */}
        <Route
          path="/admin"
          element={
            <AdminRoute>
              <Layout>
                <AdminDashboard />
              </Layout>
            </AdminRoute>
          }
        />
        
        <Route
          path="/admin/users"
          element={
            <AdminRoute>
              <Layout>
                <UserManagement />
              </Layout>
            </AdminRoute>
          }
        />
        
        <Route
          path="/admin/reviews"
          element={
            <AdminRoute>
              <Layout>
                <VerificationReview />
              </Layout>
            </AdminRoute>
          }
        />
        
        <Route
          path="/admin/system"
          element={
            <AdminRoute>
              <Layout>
                <SystemHealth />
              </Layout>
            </AdminRoute>
          }
        />

        {/* Default redirect */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        
        {/* Catch all route */}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Box>
  );
};

export default App;