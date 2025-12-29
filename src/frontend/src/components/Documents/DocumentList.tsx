import React, { useEffect, useState } from 'react';
import { Box, Typography, Card, CardContent, List, ListItem, ListItemText, Button } from '@mui/material';
import { documentsAPI, verificationsAPI } from '../../services/api';
import { useNavigate } from 'react-router-dom';

const DocumentList = () => {
  const navigate = useNavigate();
  const [docs, setDocs] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setError(null);
    try {
      const res = await documentsAPI.getDocuments();
      setDocs(res.data.documents || []);
    } catch (e: any) {
      console.error('Documents fetch error:', e);
      setError(e.response?.data?.error?.message || e.message || 'Failed to fetch documents');
    }
  };

  useEffect(() => { load(); }, []);

  const startVerify = async (doc: any) => {
    try {
      const res = await verificationsAPI.startVerification({ verification_type: 'document', document_id: doc.id });
      navigate(`/verifications/${res.data.verification.id}`);
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Failed to start verification');
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Documents
      </Typography>
      {error && <Typography color="error" sx={{ mb: 2 }}>{error}</Typography>}
      <Card>
        <CardContent>
          <List>
            {docs.map((d) => (
              <ListItem key={d.id} secondaryAction={
                <Button size="small" variant="outlined" onClick={() => startVerify(d)}>Verify</Button>
              }>
                <ListItemText
                  primary={`${d.document_type} • ${d.file_name}`}
                  secondary={
                    `Status: ${d.status}` +
                    (d.verification_summary?.confidence_score != null
                      ? ` • Confidence: ${Number(d.verification_summary.confidence_score).toFixed(2)}`
                      : '') +
                    (d.is_fraudulent != null
                      ? ` • Fraudulent: ${d.is_fraudulent ? 'Yes' : 'No'}`
                      : '') +
                    ` • Uploaded: ${new Date(d.created_at).toLocaleString()}`
                  }
                />
              </ListItem>
            ))}
            {docs.length === 0 && <Typography color="text.secondary">No documents yet.</Typography>}
          </List>
        </CardContent>
      </Card>
    </Box>
  );
};

export default DocumentList;