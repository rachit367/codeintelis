import { Loader2 } from 'lucide-react';

import { cn } from '@/lib/utils';

const sizeMap = {
  sm: 'size-4',
  md: 'size-6',
  lg: 'size-8',
};

function Spinner({ size = 'md', text, className, ...props }) {
  return (
    <div
      className={cn(
        'text-muted-foreground flex flex-col items-center justify-center gap-3 py-8',
        className
      )}
      {...props}
    >
      <Loader2 className={cn('animate-spin', sizeMap[size] || sizeMap.md)} />
      {text && <span className="text-sm">{text}</span>}
    </div>
  );
}

export { Spinner };
export default Spinner;
