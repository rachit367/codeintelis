import React from 'react';

export default function PageWrapper({ children }) {
  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-4 md:p-6 lg:p-8">
      {children}
    </div>
  );
}
