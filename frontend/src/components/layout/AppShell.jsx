import React from 'react';
import Sidebar from './Sidebar';
import TopHeader from './TopHeader';
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar';
import { Toaster } from '@/components/ui/sonner';

export default function AppShell({ user, theme, toggleTheme, onLogout, children }) {
  return (
    <SidebarProvider>
      <Sidebar />
      <SidebarInset>
        <TopHeader
          user={user}
          theme={theme}
          toggleTheme={toggleTheme}
          onLogout={onLogout}
        />
        <div className="flex min-w-0 flex-1 flex-col">{children}</div>
      </SidebarInset>
      <Toaster richColors position="top-right" />
    </SidebarProvider>
  );
}
