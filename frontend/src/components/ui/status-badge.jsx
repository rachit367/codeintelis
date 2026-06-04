import React from 'react';

import { Badge } from '@/components/ui/badge';

const STATUS_VARIANT = {
  analyzed: 'default',
  completed: 'default',
  migrating: 'secondary',
  analyzing: 'secondary',
  pending: 'outline',
  failed: 'destructive',
  error: 'destructive',
};

export default function StatusBadge({ status, label, ...props }) {
  const variant = STATUS_VARIANT[status] || 'outline';
  const text = label || (status ? status.toUpperCase() : 'UNKNOWN');
  return (
    <Badge variant={variant} {...props}>
      {text}
    </Badge>
  );
}
