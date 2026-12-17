
### break_rate=0, policy=finite_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_0_finite_fifo.svg'
set title "Flow time of C (breakdown rate 0, finite queues, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_0_finite_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=0, policy=finite_priority ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_0_finite_priority.svg'
set title "Flow time of C (breakdown rate 0, finite queues, priority)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_0_finite_priority.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=0, policy=finite_dualoven_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_0_finite_dualoven_fifo.svg'
set title "Flow time of C (breakdown rate 0, finite queues, dual oven, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_0_finite_dualoven_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over600, policy=finite_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over600_finite_fifo.svg'
set title "Flow time of C (breakdown rate 1/600, finite queues, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over600_finite_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over600, policy=finite_priority ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over600_finite_priority.svg'
set title "Flow time of C (breakdown rate 1/600, finite queues, priority)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over600_finite_priority.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over600, policy=finite_dualoven_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over600_finite_dualoven_fifo.svg'
set title "Flow time of C (breakdown rate 1/600, finite queues, dual oven, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over600_finite_dualoven_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over180, policy=finite_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over180_finite_fifo.svg'
set title "Flow time of C (breakdown rate 1/180, finite queues, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over180_finite_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over180, policy=finite_priority ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over180_finite_priority.svg'
set title "Flow time of C (breakdown rate 1/180, finite queues, priority)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over180_finite_priority.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3


### break_rate=1over180, policy=finite_dualoven_fifo ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_1over180_finite_dualoven_fifo.svg'
set title "Flow time of C (breakdown rate 1/180, finite queues, dual oven, FIFO)"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:500]
set style fill solid

plot 'output_1over180_finite_dualoven_fifo.csv' \
    using 1:2 title '1' w boxes ls 1, \
 '' using 1:3 title '2' w boxes ls 2, \
 '' using 1:4 title '4' w boxes ls 3



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_0_finite_fifo.svg'
set title "Flow time distribution (breakdown rate 0, finite queues, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_0_finite_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_0_finite_priority.svg'
set title "Flow time distribution (breakdown rate 0, finite queues, priority)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_0_finite_priority.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_0_finite_dualoven_fifo.svg'
set title "Flow time distribution (breakdown rate 0, finite queues, dual oven, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_0_finite_dualoven_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over600_finite_fifo.svg'
set title "Flow time distribution (breakdown rate 1/600, finite queues, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over600_finite_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over600_finite_priority.svg'
set title "Flow time distribution (breakdown rate 1/600, finite queues, priority)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over600_finite_priority.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over600_finite_dualoven_fifo.svg'
set title "Flow time distribution (breakdown rate 1/600, finite queues, dual oven, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over600_finite_dualoven_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over180_finite_fifo.svg'
set title "Flow time distribution (breakdown rate 1/180, finite queues, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over180_finite_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over180_finite_priority.svg'
set title "Flow time distribution (breakdown rate 1/180, finite queues, priority)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over180_finite_priority.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_1over180_finite_dualoven_fifo.svg'
set title "Flow time distribution (breakdown rate 1/180, finite queues, dual oven, FIFO)"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics ('1' 0, '2' 1, '4' 2)

plot 'output_1over180_finite_dualoven_fifo.csv' \
    using (0):2 title '1', \
  '' using (1):3 title '2', \
  '' using (2):4 title '4'



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_0_finite_fifo.svg'
set title "Frequency of flow times (breakdown rate 0, finite queues, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_0_finite_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_0_finite_priority.svg'
set title "Frequency of flow times (breakdown rate 0, finite queues, priority)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_0_finite_priority.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_0_finite_dualoven_fifo.svg'
set title "Frequency of flow times (breakdown rate 0, finite queues, dual oven, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_0_finite_dualoven_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over600_finite_fifo.svg'
set title "Frequency of flow times (breakdown rate 1/600, finite queues, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over600_finite_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over600_finite_priority.svg'
set title "Frequency of flow times (breakdown rate 1/600, finite queues, priority)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over600_finite_priority.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over600_finite_dualoven_fifo.svg'
set title "Frequency of flow times (breakdown rate 1/600, finite queues, dual oven, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over600_finite_dualoven_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over180_finite_fifo.svg'
set title "Frequency of flow times (breakdown rate 1/180, finite queues, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over180_finite_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over180_finite_priority.svg'
set title "Frequency of flow times (breakdown rate 1/180, finite queues, priority)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over180_finite_priority.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes



set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_1over180_finite_dualoven_fifo.svg'
set title "Frequency of flow times (breakdown rate 1/180, finite queues, dual oven, FIFO)"
set boxwidth (bin_width) absolute
set style fill solid 1.0 noborder

set key title "Repairmen"
set key bottom center out

set xtics auto
set xrange [0:]
set xlabel "Flow time (minutes, interval)"
set ylabel "Number of products"

bin_number(x) = floor(x/bin_width)
rounded(x) = bin_width * ( bin_number(x) + 0.5 )

plot 'output_1over180_finite_dualoven_fifo.csv' \
    using (rounded($2)):(1) title '1' smooth frequency with boxes, \
 '' using (rounded($3)):(1) title '2' smooth frequency with boxes, \
 '' using (rounded($4)):(1) title '4' smooth frequency with boxes
