# What runs in every session of every app: the 10,000 lines of examples/measure.rt (20 to 110 columns, colours in every
# fourth, always the same), and then nothing. It writes down its process and the size of its terminal in jobs.log beside it.
use strict;
my ($folder) = $0 =~ m{(.*)/};
sub note { open my $log, ">>", "$folder/jobs.log" or return; my $size = `/bin/stty size 2>&1`; chomp $size; print $log "$$ $_[0] $size\n" }
$SIG{WINCH} = sub { note("size") };
note("start");
select undef, undef, undef, 1;    # the app may still be giving the terminal its size
$| = 1;
srand 7;
for my $n (1 .. 10000) {
    my ($l, $t) = (20 + int rand 90, "");
    $t .= substr("the quick brown fox jumps over lazy dogs ", int rand 30, 1 + int rand 9) . " " while length $t < $l;
    $t = "\e[32m" . substr($t, 0, 9) . "\e[0m" . substr($t, 9) unless $n % 4;
    print "$t\n";
}
print "ready\n";
note("ready");
sleep 1000 while 1;
