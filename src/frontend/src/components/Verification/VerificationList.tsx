import React, { useEffect, useState } from 'react';
import { Box, Typography, Card, CardContent, List, ListItem, ListItemText, Button, Alert, Chip } from '@mui/material';
import { verificationsAPI } from '../../services/api';
import { useNavigate } from 'react-router-dom';

const VerificationList = () => {
  const navigate = useNavigate();
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  const load = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await verificationsAPI.getVerifications();
      setItems(res.data.verifications || []);
    } catch (e: any) {
      console.error('Verifications fetch error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to fetch verifications');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const statusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'processing': return 'warning';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Verifications
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Card>
        <CardContent>
          {loading && <Typography color="text.secondary">Loading...</Typography>}
          {!loading && (
            <List>
              {items.map((v) => (
                <ListItem
                  key={v.id}
                  secondaryAction={
                    <Button size="small" variant="outlined" onClick={() => navigate(`/verifications/${v.id}`)}>
                      View
                    </Button>
                  }
                >
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography>{v.verification_type}</Typography>
                        <Chip size="small" label={v.status} color={statusColor(v.status) as any} />
                      </Box>
                    }
                    secondary={`Created: ${new Date(v.created_at).toLocaleString()} • Verified: ${String(v.is_verified)}`}
                  />
                </ListItem>
              ))}
              {items.length === 0 && <Typography color="text.secondary">No verifications yet.</Typography>}
            </List>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default VerificationList;