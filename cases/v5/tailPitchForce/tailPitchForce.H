#ifndef RBD_restraints_tailPitchForce_H
#define RBD_restraints_tailPitchForce_H

#include "rigidBodyRestraint.H"
#include "Switch.H"

namespace Foam
{
namespace RBD
{
namespace restraints
{

// Pitch-dependent tail force. No tail mesh and no tail flow.
// Ft = ramp * q * St * a * (alpha0 + thetaUp - incidence)
// thetaUp is positive nose-up. The force is vertical and applied at the tail point.
class tailPitchForce
:
    public restraint
{
    point refAttachmentPt_;
    label pitchDof_;
    Switch positivePitchIsNoseUp_;
    scalar rho_;
    scalar uInf_;
    scalar area_;
    scalar liftSlope_;
    scalar alpha0_;
    scalar incidence_;
    scalar rampStart_;
    scalar rampDuration_;
    mutable bool loggedHeader_;

    scalar ramp(const scalar t) const;

public:

    TypeName("tailPitchForce");

    tailPitchForce
    (
        const word& name,
        const dictionary& dict,
        const rigidBodyModel& model
    );

    virtual autoPtr<restraint> clone() const
    {
        return autoPtr<restraint>(new tailPitchForce(*this));
    }

    virtual ~tailPitchForce();

    virtual void restrain
    (
        scalarField& tau,
        Field<spatialVector>& fx,
        const rigidBodyModelState& state
    ) const;

    virtual bool read(const dictionary& dict);

    virtual void write(Ostream&) const;
};

}
}
}

#endif
