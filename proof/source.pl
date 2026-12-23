# Fills in a proof crate's source with the code that the app runs, so that a proof can't be of an old copy.
# usage: perl source.pl REPOSITORY [FROM TO] < lib.rt.in > lib.rt
#   `// const FILE NAME` on a line of its own becomes that constant.
#   `// struct FILE NAME` becomes that struct with its derives.
#   `// body FILE` after a function's signature and contract becomes the body of the function of that name. The signature
#   has to be the same but for `pub`, and nothing else of the app's text is changed.
# With FROM, which has to be in one place, that is replaced by TO, for a proof that has to fail.
use strict; use warnings;
my ($root, $from, $to) = @ARGV;
@ARGV = ();
my ($signature, $broken, %text) = ('', 0);
sub text { my $f = shift; $text{$f} //= do { local $/; open my $h, '<', "$root/$f" or die "$f: $!\n"; <$h> } }
while (my $line = <STDIN>) {
    if ($line =~ m{^// const (\S+) (\w+)$}) {
        text($1) =~ /^((?:pub(?:\(crate\))? )?const $2: .*;)$/m or die "no constant in $line";
        print "$1\n";
    } elsif ($line =~ m{^// struct (\S+) (\w+)$}) {
        text($1) =~ /^(#\[derive\([^\n]*\n(?:pub )?struct $2 (?:\{[^\n]*\}|\{\n.*?^\}))$/ms or die "no struct in $line";
        print "$1\n";
    } elsif ($line =~ m{^// body (\S+)$}) {
        my $file = $1;
        my $plain = $signature =~ s/^pub(?:\(crate\))? //r;
        my $at = quotemeta $plain;
        my @found = text($file) =~ /^(?:pub(?:\(crate\))? )?$at (\{ [^\n]* \}|\{\n.*?^\})$/msg;
        @found == 1 or die "$file has no such function: $plain\n";
        if (defined $from and (my $place = index $found[0], $from) >= 0) {
            substr($found[0], $place, length $from) = $to;
            $broken += 1 + (index($found[0], $from, $place + length $to) >= 0);
        }
        print "$found[0]\n";
    } else {
        $signature = $1 if $line =~ /^((?:pub(?:\(crate\))? )?fn .*\S)\s*$/;
        print $line;
    }
}
die "'$from' is in $broken places\n" if defined $from and $broken != 1;
