import { Injectable } from '@angular/core';
import { BehaviorSubject, from, map } from 'rxjs';
import { supabase } from './supabase.client';
import type { Session, User } from '@supabase/supabase-js';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private sessionSubject = new BehaviorSubject<Session | null>(null);
  readonly session$ = this.sessionSubject.asObservable();
  readonly user$ = this.session$.pipe(map((session) => session?.user ?? null));

  constructor() {
    supabase.auth.getSession().then(({ data }) => {
      this.sessionSubject.next(data.session ?? null);
      this.updateGlobalToken(data.session?.access_token ?? null);
    });

    supabase.auth.onAuthStateChange((_event, session) => {
      this.sessionSubject.next(session ?? null);
      this.updateGlobalToken(session?.access_token ?? null);
    });
  }

  signIn(email: string, password: string) {
    return from(supabase.auth.signInWithPassword({ email, password }));
  }

  signUp(email: string, password: string, metadata?: Record<string, string>) {
    return from(
      supabase.auth.signUp({
        email,
        password,
        options: metadata ? { data: metadata } : undefined
      })
    );
  }

  signOut() {
    return from(supabase.auth.signOut());
  }

  getUser(): Promise<User | null> {
    return supabase.auth.getUser().then(({ data }) => data.user ?? null);
  }

  private updateGlobalToken(token: string | null) {
    if (typeof window !== 'undefined') {
      (window as { SALUD_IA_ACCESS_TOKEN?: string }).SALUD_IA_ACCESS_TOKEN = token || '';
    }
  }
}
