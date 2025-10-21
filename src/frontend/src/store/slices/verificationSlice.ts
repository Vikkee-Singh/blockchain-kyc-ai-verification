import { createSlice } from '@reduxjs/toolkit';

const verificationSlice = createSlice({
  name: 'verifications',
  initialState: {
    verifications: [],
    loading: false,
    error: null,
  },
  reducers: {},
});

export default verificationSlice.reducer;