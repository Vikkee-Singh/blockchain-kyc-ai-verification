import React, { useEffect } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Avatar,
  LinearProgress,
  Chip,
  Button,
} from '@mui/material';
import {
  Person,
  Description,
  Verified,
  AccountTree,
  Upload,
  TrendingUp,
} from '@mui/icons-material';
import { useAppDispatch, useAppSelector } from '../../store/hooks';
import { useNavigate } from 'react-router-dom';
import { getProfile } from '../../store/slices/authSlice';

const Dashboard = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { user } = useAppSelector((state) => state.auth);

  useEffect(() => {
    // Always refresh profile on dashboard mount to update counts
    dispatch(getProfile());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const kycStatusColor = (status: string) => {
    switch (status) {
      case 'approved': return 'success';
      case 'pending': return 'warning';
      case 'in_progress': return 'info';
      case 'rejected': return 'error';
      default: return 'default';
    }
  };

  const getKycProgress = (level: number) => {
    return (level / 3) * 100;
  };

  if (!user) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: 400 }}>
        <LinearProgress sx={{ width: 300 }} />
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 'bold', mb: 4 }}>
        Welcome back, {user.first_name}!
      </Typography>

      {/* Welcome Card */}
      <Card sx={{ mb: 4, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white' }}>
        <CardContent sx={{ p: 4 }}>
          <Grid container spacing={3} alignItems="center">
            <Grid item>
              <Avatar
                sx={{
                  width: 80,
                  height: 80,
                  bgcolor: 'rgba(255,255,255,0.2)',
                  fontSize: '2rem',
                }}
              >
                {user.first_name?.charAt(0)}{user.last_name?.charAt(0)}
              </Avatar>
            </Grid>
            <Grid item xs>
              <Typography variant="h5" gutterBottom sx={{ fontWeight: 'bold' }}>
                {user.full_name}
              </Typography>
              <Typography variant="body1" sx={{ opacity: 0.9, mb: 2 }}>
                {user.email}
              </Typography>
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                <Chip
                  label={`KYC: ${user.kyc_status.toUpperCase()}`}
                  color={kycStatusColor(user.kyc_status) as any}
                  sx={{ color: 'white', fontWeight: 'bold' }}
                />
                <Chip
                  label={`Level ${user.kyc_level}`}
                  variant="outlined"
                  sx={{ color: 'white', borderColor: 'white' }}
                />
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Avatar sx={{ bgcolor: 'primary.main', mr: 2 }}>
                  <Description />
                </Avatar>
                <Typography variant="h6">Documents</Typography>
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 'bold', mb: 1 }}>
                {user.verification_summary?.documents_count || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Total uploaded
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Avatar sx={{ bgcolor: 'success.main', mr: 2 }}>
                  <Verified />
                </Avatar>
                <Typography variant="h6">Verifications</Typography>
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 'bold', mb: 1 }}>
                {user.verification_summary?.verifications_count || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Completed
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Avatar sx={{ bgcolor: 'warning.main', mr: 2 }}>
                  <TrendingUp />
                </Avatar>
                <Typography variant="h6">Risk Score</Typography>
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 'bold', mb: 1 }}>
                {(user.verification_summary?.risk_score || 0).toFixed(1)}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Current rating
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Avatar sx={{ bgcolor: 'info.main', mr: 2 }}>
                  <AccountTree />
                </Avatar>
                <Typography variant="h6">Blockchain</Typography>
              </Box>
              <Typography variant="h4" sx={{ fontWeight: 'bold', mb: 1 }}>
                {user.wallet_address ? 'Connected' : 'Not Set'}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Wallet status
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* KYC Progress */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ fontWeight: 'bold' }}>
                KYC Verification Progress
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Level {user.kyc_level} of 3</Typography>
                  <Typography variant="body2">{getKycProgress(user.kyc_level)}%</Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={getKycProgress(user.kyc_level)}
                  sx={{ height: 8, borderRadius: 4 }}
                />
              </Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                Complete your KYC verification to access all features
              </Typography>
              <Button
                variant="contained"
                startIcon={<Upload />}
                onClick={() => navigate('/documents/upload')}
                sx={{ mr: 2 }}
              >
                Upload Document
              </Button>
              <Button
                variant="outlined"
                onClick={() => navigate('/verifications')}
              >
                View Verifications
              </Button>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ fontWeight: 'bold' }}>
                Quick Actions
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<Description />}
                  onClick={() => navigate('/documents')}
                >
                  Manage Documents
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<Verified />}
                  onClick={() => navigate('/verifications')}
                >
                  Check Verifications
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<AccountTree />}
                  onClick={() => navigate('/blockchain')}
                >
                  Blockchain Status
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<Person />}
                  onClick={() => navigate('/profile')}
                >
                  Edit Profile
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;