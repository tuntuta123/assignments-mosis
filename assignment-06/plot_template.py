def make_plot_products_script(
    break_label: str,
    break_title: str,
    policy_label: str,
    policy_title: str,
    repairmen: list[int],
    gen_num: int,
):
    return (f"""
### break_rate={break_label}, policy={policy_label} ###

set terminal svg size 1200 900

# plot 1. x-axis: shipped C, y-axis: flow time

set out 'plot_products_{break_label}_{policy_label}.svg'
set title "Flow time of C (breakdown rate {break_title}, {policy_title})"
set xlabel "Shipped C #"
set ylabel "Minutes"
set key title "Repairmen"
set key bottom center out
set key horizontal

set xrange [0:{gen_num}]
set style fill solid

plot 'output_{break_label}_{policy_label}.csv' \\
    """ + ", \\\n '' ".join([
        f"using 1:{i+2} title '{count}' w boxes ls {i+1}"
        for i, count in enumerate(repairmen)
    ]))


def make_plot_box_script(
    break_label: str,
    break_title: str,
    policy_label: str,
    policy_title: str,
    repairmen: list[int],
    gen_num: int,
):
    return (f"""

set terminal svg size 1200 900

# plot 2. x-axis: number of repairmen, y-axis: flow times

set out 'plot_box_{break_label}_{policy_label}.svg'
set title "Flow time distribution (breakdown rate {break_title}, {policy_title})"
set style fill solid 0.25 border -1
set style boxplot outliers pointtype 7
set style data boxplot
set key off

set xlabel "Repairmen"
unset xrange
unset yrange

set xtics (""" + ', '.join([f"'{count}' {i}"
    for i, count in enumerate(repairmen)]) + f""")

plot 'output_{break_label}_{policy_label}.csv' \\
    """ + ", \\\n  '' ".join([
        f"using ({i}):{i+2} title '{count}'"
        for i, count in enumerate(repairmen)
    ]))


def make_plot_frequency_script(
    break_label: str,
    break_title: str,
    policy_label: str,
    policy_title: str,
    repairmen: list[int],
    gen_num: int,
):
    return (f"""

set terminal svg size 1200 900

# plot 3. x-axis: flow time interval, y-axis: number of products

bin_width = 5;  # 5 minutes

set out 'plot_freq_{break_label}_{policy_label}.svg'
set title "Frequency of flow times (breakdown rate {break_title}, {policy_title})"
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

plot 'output_{break_label}_{policy_label}.csv' \\
    """ + ", \\\n '' ".join([
        f"using (rounded(${i+2})):(1) title '{count}' smooth frequency with boxes"
        for i, count in enumerate(repairmen)
    ]))
