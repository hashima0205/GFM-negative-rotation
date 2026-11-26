"""Construct the on-fault admittance while retaining every controller parameter."""
function shunt_stage(prefault::Stage, bus, conductance, susceptance)
    @assert bus in GFMModel.NONSLACK && conductance>=0
    nonslack = GFMModel.NONSLACK
    Y = copy(prefault.Y)
    Y[bus,bus] += complex(conductance,susceptance)
    injection = zeros(ComplexF64,length(nonslack),length(BUS))
    for (j,b) in enumerate(BUS)
        injection[findfirst(==(b),nonslack),j] = 1
    end
    W = copy(prefault.W)
    v0 = copy(prefault.v0)
    W[nonslack,:] = Y[nonslack,nonslack] \ injection
    v0[nonslack] = -(Y[nonslack,nonslack] \ Y[nonslack,SLACK])
    Stage(prefault.config,"fault",Y,W,v0)
end
