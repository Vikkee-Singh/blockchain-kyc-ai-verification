import React, { useEffect, useState } from 'react';
import { Box, Typography, Card, CardContent, Button, Alert } from '@mui/material';
import { useParams } from 'react-router-dom';
import { verificationsAPI, blockchainAPI } from '../../services/api';

const VerificationDetails = () => {
  const { id } = useParams();
  const [verification, setVerification] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [chainResult, setChainResult] = useState<any>(null);

  const load = async () => {
    setError(null);
    try {
      if (!id) return;
      const res = await verificationsAPI.getVerification(id);
      setVerification(res.data.verification);
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Failed to fetch verification');
    }
  };

  useEffect(() => { load(); }, [id]);

  const verifyOnChain = async () => {
    setError(null);
    setChainResult(null);
    try {
      if (!id) return;
      const res = await blockchainAPI.verifyOnChain(id);
      setChainResult(res.data.verification_result || res.data);
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'On-chain verification failed');
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Verification Details
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Card>
        <CardContent>
          {!verification ? (
            <Typography color="text.secondary">Loading...</Typography>
          ) : (
            <Box>
              <Typography variant="h6">Status: {verification.status}</Typography>
              <Typography>Type: {verification.verification_type}</Typography>
              <Typography>Is Verified: {String(verification.is_verified)}</Typography>
              <Typography>Confidence: {verification.confidence_score ?? 'N/A'}</Typography>
              {verification.blockchain_hash && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="subtitle1">Blockchain</Typography>
                  <Typography>Tx Hash: {verification.blockchain_hash}</Typography>
                  <Typography>IPFS: {verification.ipfs_hash || 'N/A'}</Typography>
                  <Button variant="outlined" sx={{ mt: 1 }} onClick={verifyOnChain}>Verify On Chain</Button>
                </Box>
              )}
            </Box>
          )}
        </CardContent>
      </Card>

      {chainResult && (
        <Card sx={{ mt: 2 }}>
          <CardContent>
            <Typography variant="h6">On-Chain Verification Result</Typography>
            <Typography>Valid: {String(chainResult.is_valid)}</Typography>
            <Typography>Matches: {String(chainResult.matches)}</Typography>
          </CardContent>
        </Card>
      )}
    </Box>
  );
};

export default VerificationDetails;