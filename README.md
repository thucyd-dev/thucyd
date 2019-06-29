![Thucyd Package](images/thucyd-logo.4x.png)

# Select signal processing filters for realtime applications

## What is `thucyd`?

`thucyd` is an open-source library of Python-centric code that delivers implementations of digital, realtime filters that are not currently found elsewhere. These filters are designed to analyze time-series data at one or more timescales of the user's choosing. 

Additional modules are included that relate indirectly to time-series analysis and implement analytics that are not yet more broadly available. In particular, the `eigen` module implements the mathematics behind a _consistently oriented basis for eigenanalysis_. 


## Principal Subpackages

#### Filters

The `thucyd.filter` subpackage is under development. 

#### Eigen

The `thucyd.eigen` subpackage exposes two reentrant functions:
 
- `orient_eigenvectors(V, E)`
- `generate_rotation(theta_mtx, subspace=0)`
 
The first returns a _consistently oriented_ eigenvector basis, [see 1](#references), along with related results from the calculation. 

The second generates a rotation matrix that will rotate the identity matrix (which is an oriented basis) into the eigenbasis defined by the angles recorded in `theta_mtx`. 


## Package Installation


## Licence

[Apacha License 2.0](LICENSE)


## Why `thucyd`

[Thucydides](https://en.wikipedia.org/wiki/Thucydides) was the first Western writer and historian who applied scientific principles to the recording of Western history. Although Herodotus, who predates Thucydides by less than a generation, started the transformation away from the epic poetry enshrined by Homer to a more objective record, it was Thucydides who engaged in inquiry and cross validation of all accounts in his History of the Peloponnesian Wars.

The `thucyd` package honors the great historian by delivering implementations of signal-processing analytics that have been thoroughly researched and validated, and continues the tradition of inquiry by focusing on all the ways that rigorous signal processing theory can be applied to the financial markets and other machine-learning disciplines. 


## Buell Lane Press

[Buell Lane Press](https://buell-lane-press.co) is the package sponsor. 


## References

1. _A Consistently Oriented Basis for Eigenanalysis_, J. Damask, 2019.

