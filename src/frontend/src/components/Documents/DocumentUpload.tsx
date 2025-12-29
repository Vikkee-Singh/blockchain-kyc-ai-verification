import React, { useEffect, useState } from 'react';
import { Box, Typography, Card, CardContent, Grid, TextField, Button, Alert, MenuItem } from '@mui/material';
import { documentsAPI, verificationsAPI } from '../../services/api';
import { useNavigate } from 'react-router-dom';

const DocumentUpload = () => {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [documentType, setDocumentType] = useState('passport');
  const [types, setTypes] = useState<{ value: string; label: string }[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadTypes = async () => {
      try {
        const res = await documentsAPI.getDocumentTypes();
        setTypes(res.data.document_types || []);
      } catch (e: any) {
        // fallback
        setTypes([
          { value: 'passport', label: 'Passport' },
          { value: 'drivers_license', label: 'Driver License' },
          { value: 'national_id', label: 'National ID' },
        ]);
      }
    };
    loadTypes();
  }, []);

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFile(e.target.files?.[0] || null);
  };

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null); setSuccess(null);
    if (!file) { setError('Please select a file'); return; }
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('document_type', documentType);
      const uploadRes = await documentsAPI.uploadDocument(formData);
      const doc = uploadRes.data.document;
      setSuccess('Uploaded. Starting verification...');
      // Start verification
      const startRes = await verificationsAPI.startVerification({ verification_type: 'document', document_id: doc.id });
      const v = startRes.data.verification;
      navigate(`/verifications/${v.id}`);
    } catch (e: any) {
      setError(e.response?.data?.error?.message || 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Upload Document
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }}>{success}</Alert>}

      <Card>
        <CardContent>
          <Box component="form" onSubmit={onSubmit}>
            <Grid container spacing={2}>
              <Grid item xs={12} md={6}>
                <TextField select label="Document Type" value={documentType} onChange={(e) => setDocumentType(e.target.value)} fullWidth>
                  {types.map((t) => (
                    <MenuItem key={t.value} value={t.value}>{t.label}</MenuItem>
                  ))}
                </TextField>
              </Grid>
              <Grid item xs={12} md={6}>
                <Button variant="outlined" component="label" fullWidth>
                  {file ? file.name : 'Choose File'}
                  <input type="file" hidden onChange={onFileChange} />
                </Button>
              </Grid>

              <Grid item xs={12}>
                <Button type="submit" variant="contained" disabled={loading}>
                  {loading ? 'Uploading...' : 'Upload & Verify'}
                </Button>
              </Grid>
            </Grid>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default DocumentUpload;