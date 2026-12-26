#include "tailPitchForce.H"
#include "rigidBodyModelState.H"
#include "addToRunTimeSelectionTable.H"
#include "Pstream.H"
#include "OFstream.H"
#include "fileName.H"

namespace Foam
{
namespace RBD
{
namespace restraints
{
    defineTypeNameAndDebug(tailPitchForce, 0);

    addToRunTimeSelectionTable
    (
        restraint,
        tailPitchForce,
        dictionary
    );
}
}
}


Foam::RBD::restraints::tailPitchForce::tailPitchForce
(
    const word& name,
    const dictionary& dict,
    const rigidBodyModel& model
)
:
    restraint(name, dict, model),
    loggedHeader_(false)
{
    read(dict);
}


Foam::RBD::restraints::tailPitchForce::~tailPitchForce()
{}


Foam::scalar Foam::RBD::restraints::tailPitchForce::ramp(const scalar t) const
{
    if (rampDuration_ <= small)
    {
        return t >= rampStart_ ? 1 : 0;
    }

    return min(max((t - rampStart_)/rampDuration_, scalar(0)), scalar(1));
}


void Foam::RBD::restraints::tailPitchForce::restrain
(
    scalarField& tau,
    Field<spatialVector>& fx,
    const rigidBodyModelState& state
) const
{
    const scalar qPitch = state.q()[pitchDof_];
    const scalar thetaUp = positivePitchIsNoseUp_ ? qPitch : -qPitch;
    const scalar qInf = 0.5*rho_*sqr(uInf_);
    const scalar Ft =
        ramp(state.t())*qInf*area_*liftSlope_*(alpha0_ + thetaUp - incidence_);

    const vector force(0, 0, Ft);
    const point attachmentPt = bodyPoint(refAttachmentPt_);
    const vector moment(attachmentPt ^ force);

    fx[masterBodyIndex_] += spatialVector(moment, force);

    if (Pstream::master())
    {
        const fileName logFile = "tailPitchForce.dat";
        OFstream os(logFile, IOstream::ASCII, IOstream::currentVersion, IOstream::UNCOMPRESSED, true);

        if (!loggedHeader_)
        {
            os << "# time qPitch_deg thetaUp_deg Ft_N ramp" << nl;
            loggedHeader_ = true;
        }

        os << state.t() << ' '
           << radToDeg(qPitch) << ' '
           << radToDeg(thetaUp) << ' '
           << Ft << ' '
           << ramp(state.t()) << nl;
    }
}


bool Foam::RBD::restraints::tailPitchForce::read(const dictionary& dict)
{
    restraint::read(dict);

    coeffs_.lookup("refAttachmentPt") >> refAttachmentPt_;
    pitchDof_ = coeffs_.lookup<label>("pitchDof");
    positivePitchIsNoseUp_ = coeffs_.lookupOrDefault<Switch>("positivePitchIsNoseUp", true);
    rho_ = coeffs_.lookup<scalar>("rho");
    uInf_ = coeffs_.lookup<scalar>("U");
    area_ = coeffs_.lookup<scalar>("area");
    liftSlope_ = coeffs_.lookup<scalar>("liftSlope");
    alpha0_ = coeffs_.lookup<scalar>("alpha0");
    incidence_ = coeffs_.lookup<scalar>("incidence");
    rampStart_ = coeffs_.lookupOrDefault<scalar>("rampStart", 0);
    rampDuration_ = coeffs_.lookupOrDefault<scalar>("rampDuration", 0);

    return true;
}


void Foam::RBD::restraints::tailPitchForce::write(Ostream& os) const
{
    restraint::write(os);
    writeEntry(os, "refAttachmentPt", refAttachmentPt_);
    writeEntry(os, "pitchDof", pitchDof_);
    writeEntry(os, "area", area_);
    writeEntry(os, "incidence", incidence_);
}
