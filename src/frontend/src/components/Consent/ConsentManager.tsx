import React, { useEffect, useState } from 'react';
import { Box, Card, CardContent, Typography, TextField, Button, Alert, Grid } from '@mui/material';
import { blockchainAPI } from '../../services/api';

const ConsentManager = () => {
  const [institution, setInstitution] = useState('');
  const [identityKey, setIdentityKey] = useState('');
  const [audit, setAudit] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadAudit = async () => {
    setError(null);
    try {
      const res = await blockchainAPI.getIdentityAudit(identityKey);
      setAudit(res.data.audit.audit_trail || res.data.audit.audit || []);
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Failed to fetch audit');
    }
  };

  const registerIdentity = async () => {
    setError(null); setSuccess(null);
    try {
      const res = await blockchainAPI.registerIdentity(identityKey);
      if (res.data.result?.success) setSuccess('Identity registered on chain');
      else setError(res.data.result?.error || 'Registration failed');
      await loadAudit();
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Registration failed');
    }
  };

  const grant = async () => {
    setError(null); setSuccess(null);
    try {
      const res = await blockchainAPI.grantIdentityAccess({ institution_address: institution, identity_hash_text: identityKey });
      if (res.data.result?.success) setSuccess('Access granted'); else setError(res.data.result?.error || 'Grant failed');
      await loadAudit();
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Grant failed');
    }
  };

  const revoke = async () => {
    setError(null); setSuccess(null);
    try {
      const res = await blockchainAPI.revokeIdentityAccess({ institution_address: institution, identity_hash_text: identityKey });
      if (res.data.result?.success) setSuccess('Access revoked'); else setError(res.data.result?.error || 'Revoke failed');
      await loadAudit();
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Revoke failed');
    }
  };

  useEffect(() => { if (identityKey) loadAudit(); }, [identityKey]);

  return (
    <Box>
      <Typography variant="h5" gutterBottom>Consent Management</Typography>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }}>{success}</Alert>}
      <Card>
        <CardContent>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <TextField label="Identity Key (default email)" value={identityKey} onChange={(e) => setIdentityKey(e.target.value)} fullWidth />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField label="Institution Address (0x...)" value={institution} onChange={(e) => setInstitution(e.target.value)} fullWidth />
            </Grid>
            <Grid item xs={12}>
              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button variant="contained" onClick={registerIdentity}>Register Identity</Button>
                <Button variant="outlined" onClick={grant}>Grant Access</Button>
                <Button variant="outlined" color="error" onClick={revoke}>Revoke Access</Button>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      <Box sx={{ mt: 3 }}>
        <Typography variant="h6">Audit Trail</Typography>
        {audit.length === 0 ? (
          <Typography color="text.secondary">No audit entries yet.</Typography>
        ) : (
          <Card sx={{ mt: 1 }}>
            <CardContent>
              {audit.map((entry, idx) => (
                <Box key={idx} sx={{ py: 1, borderBottom: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="body2">Institution: {entry.institution}</Typography>
                  <Typography variant="body2">Granted: {String(entry.granted)}</Typography>
                  <Typography variant="body2">Timestamp: {new Date((entry.timestamp || 0) * 1000).toLocaleString()}</Typography>
                </Box>
              ))}
            </CardContent>
          </Card>
        )}
      </Box>
    </Box>
  );
};

export default ConsentManager;