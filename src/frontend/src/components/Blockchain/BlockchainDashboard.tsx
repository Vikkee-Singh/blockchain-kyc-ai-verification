import React, { useEffect, useState } from 'react';
import { Box, Typography, Card, CardContent, Grid, Alert, TextField, Button, Chip, List, ListItem, ListItemText } from '@mui/material';
import { blockchainAPI } from '../../services/api';

const BlockchainDashboard = () => {
  const [status, setStatus] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [wallet, setWallet] = useState<string>('');
  const [consentIdentityText, setConsentIdentityText] = useState<string>('');
  const [institution, setInstitution] = useState<string>('');
  const [audit, setAudit] = useState<any>(null);

  const loadStatus = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await blockchainAPI.getBlockchainStatus();
      setStatus(res.data.blockchain_status);
    } catch (e: any) {
      console.error('Blockchain status error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to fetch blockchain status');
    } finally {
      setLoading(false);
    }
  };

  const registerWallet = async () => {
    setError(null);
    try {
      const res = await blockchainAPI.registerWallet({ wallet_address: wallet });
      await loadStatus();
    } catch (e: any) {
      console.error('Register wallet error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to register wallet');
    }
  };

  const registerIdentity = async () => {
    setError(null);
    try {
      await blockchainAPI.registerIdentity(consentIdentityText || undefined);
      await fetchAudit();
    } catch (e: any) {
      console.error('Register identity error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to register identity');
    }
  };

  const grantAccess = async () => {
    setError(null);
    try {
      await blockchainAPI.grantIdentityAccess({ institution_address: institution, identity_hash_text: consentIdentityText || undefined });
      await fetchAudit();
    } catch (e: any) {
      console.error('Grant access error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to grant access');
    }
  };

  const revokeAccess = async () => {
    setError(null);
    try {
      await blockchainAPI.revokeIdentityAccess({ institution_address: institution, identity_hash_text: consentIdentityText || undefined });
      await fetchAudit();
    } catch (e: any) {
      console.error('Revoke access error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to revoke access');
    }
  };

  const fetchAudit = async () => {
    setError(null);
    try {
      const res = await blockchainAPI.getIdentityAudit(consentIdentityText || undefined);
      setAudit(res.data.audit);
    } catch (e: any) {
      console.error('Audit fetch error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to fetch audit');
    }
  };

  useEffect(() => { loadStatus(); }, []);

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Blockchain Dashboard
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Connection</Typography>
              {loading && <Typography color="text.secondary">Loading...</Typography>}
              {!loading && status && (
                <Box>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                    <Chip label={status.connected ? 'Blockchain Connected' : 'Blockchain Unavailable'} color={status.connected ? 'success' : 'error'} />
                    <Chip label={status.ipfs_connected ? 'IPFS Connected' : 'IPFS Unavailable'} color={status.ipfs_connected ? 'success' : 'error'} />
                  </Box>
                  <Typography>Network: {status.network?.name || status.network || 'N/A'}</Typography>
                  <Typography>Latest Block: {status.block_number ?? 'N/A'}</Typography>
                  <Typography>Account: {status.account ?? 'N/A'}</Typography>
                  <Typography>Balance: {status.balance ?? 'N/A'}</Typography>
                  <Box sx={{ mt: 2 }}>
                    <Typography variant="subtitle1">Contracts</Typography>
                    <List>
                      {Object.entries(status.contract_addresses || {}).map(([name, addr]) => (
                        <ListItem key={name}>
                          <ListItemText primary={name} secondary={String(addr)} />
                        </ListItem>
                      ))}
                      {(!status.contract_addresses || Object.keys(status.contract_addresses).length === 0) && (
                        <Typography color="text.secondary">No contracts configured.</Typography>
                      )}
                    </List>
                  </Box>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Wallet</Typography>
              <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
                <TextField fullWidth label="Wallet Address (0x...)" value={wallet} onChange={(e) => setWallet(e.target.value)} />
                <Button variant="contained" onClick={registerWallet}>Register</Button>
              </Box>
              <Typography color="text.secondary">Register or update your wallet to use blockchain features.</Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Identity Consent</Typography>
              <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
                <TextField fullWidth label="Identity Text (optional)" value={consentIdentityText} onChange={(e) => setConsentIdentityText(e.target.value)} />
                <Button variant="outlined" onClick={registerIdentity}>Register Identity</Button>
              </Box>
              <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
                <TextField fullWidth label="Institution Address (0x...)" value={institution} onChange={(e) => setInstitution(e.target.value)} />
                <Button variant="contained" onClick={grantAccess}>Grant Access</Button>
                <Button variant="outlined" color="error" onClick={revokeAccess}>Revoke Access</Button>
              </Box>
              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button variant="text" onClick={fetchAudit}>Refresh Audit</Button>
              </Box>
              {audit && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="subtitle1">Audit Trail</Typography>
                  <pre style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(audit, null, 2)}</pre>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default BlockchainDashboard;