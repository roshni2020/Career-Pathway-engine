import React from 'react';
import { cn } from '../../lib/utils';

export function ErrorText({ children }) {
  return <p className="text-sm text-danger">{children}</p>;
}

export function EmptyState({ icon: Icon, children }) {
  return (
    <div className="flex flex-col items-center gap-2 py-8 text-center">
      {Icon && <Icon size={24} className="text-muted-foreground" />}
      <p className="text-sm text-muted-foreground">{children}</p>
    </div>
  );
}

export function Skeleton({ className }) {
  return <div className={cn('animate-pulse rounded-md bg-muted', className)} />;
}
