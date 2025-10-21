import { configureStore } from '@reduxjs/toolkit';
import authSlice from './slices/authSlice';
import documentSlice from './slices/documentSlice';
import verificationSlice from './slices/verificationSlice';
import blockchainSlice from './slices/blockchainSlice';
import uiSlice from './slices/uiSlice';

export const store = configureStore({
  reducer: {
    auth: authSlice,
    documents: documentSlice,
    verifications: verificationSlice,
    blockchain: blockchainSlice,
    ui: uiSlice,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['persist/PERSIST', 'persist/REHYDRATE'],
      },
    }),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;