import { api } from './api';
import type {
  User,
  AuthTokens,
  LoginRequest,
  RegisterRequest,
  GoogleAuthRequest,
} from '@/types';

interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export const authService = {
  async login(data: LoginRequest): Promise<{ user: User; tokens: AuthTokens }> {
    const formData = new URLSearchParams();
    formData.append('username', data.email);
    formData.append('password', data.password);

    const response = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Login failed');
    }

    const result: AuthResponse = await response.json();
    return {
      user: result.user,
      tokens: {
        accessToken: result.access_token,
        refreshToken: result.refresh_token,
        tokenType: result.token_type,
      },
    };
  },

  async register(data: RegisterRequest): Promise<{ user: User; tokens: AuthTokens }> {
    const result = await api.post<AuthResponse>('/auth/register', {
      email: data.email,
      password: data.password,
      first_name: data.firstName,
      last_name: data.lastName,
    });

    return {
      user: result.user,
      tokens: {
        accessToken: result.access_token,
        refreshToken: result.refresh_token,
        tokenType: result.token_type,
      },
    };
  },

  async googleAuth(data: GoogleAuthRequest): Promise<{ user: User; tokens: AuthTokens }> {
    const result = await api.post<AuthResponse>('/auth/google', {
      credential: data.credential,
    });

    return {
      user: result.user,
      tokens: {
        accessToken: result.access_token,
        refreshToken: result.refresh_token,
        tokenType: result.token_type,
      },
    };
  },

  async refreshTokens(refreshToken: string): Promise<AuthTokens> {
    const result = await api.post<TokenResponse>('/auth/refresh', {
      refresh_token: refreshToken,
    });

    return {
      accessToken: result.access_token,
      refreshToken: result.refresh_token,
      tokenType: result.token_type,
    };
  },

  async logout(refreshToken: string): Promise<void> {
    await api.post('/auth/logout', { refresh_token: refreshToken });
  },

  async getCurrentUser(): Promise<User> {
    return api.get<User>('/users/me');
  },

  async requestPasswordReset(email: string): Promise<void> {
    await api.post('/auth/password-reset/request', { email });
  },

  async resetPassword(token: string, newPassword: string): Promise<void> {
    await api.post('/auth/password-reset/confirm', {
      token,
      new_password: newPassword,
    });
  },

  async verifyEmail(token: string): Promise<void> {
    await api.post('/auth/verify-email', { token });
  },

  async resendVerificationEmail(): Promise<void> {
    await api.post('/auth/resend-verification');
  },

  async changePassword(currentPassword: string, newPassword: string): Promise<void> {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },
};
