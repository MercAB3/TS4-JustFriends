"""MercAB3 Partner Fix 1.0.0 - keep ex-partners from coming back after a reload or travel.

EA adds a Sim to steady_sim_ids when the Partner bit is added, but never takes
them off when it is removed. The stale entry is saved, and the family tree uses
it to add the Partner bit again on the next load. Deleting a whole relationship
has the same problem, because EA then drops its bits without removing them one by one.
"""
import functools

import services
import sims4.commands
import sims4.log
from relationships.data.bidirectional_relationship_data import BidirectionalRelationshipData
from relationships.global_relationship_tuning import RelationshipGlobalTuning

VERSION = '1.0.0'
logger = sims4.log.Logger('MercAB3PartnerFix')


def _forget_partner(sim_id, other_id):
    sim_info = services.sim_info_manager().get(sim_id)
    if sim_info is not None and other_id in sim_info.steady_sim_ids:
        # EA's own method: also removes the family tree link.
        sim_info.update_steady_sim_ids(other_id, False)


def _is_couple_bit(bit):
    """Partner, Engaged or Promised. EA can save any promised couple in the partner list too,
    so a promise that ends would otherwise come back as a partnership."""
    if bit is None:
        return False
    return (bit is RelationshipGlobalTuning.STEADY_RELATIONSHIP_BIT
            or bit in RelationshipGlobalTuning.SIGNIFICANT_OTHER_RELATIONSHIP_BITS)


_original_remove_bit = BidirectionalRelationshipData.remove_bit


@functools.wraps(_original_remove_bit)
def _remove_bit(self, bit, *args, **kwargs):
    result = _original_remove_bit(self, bit, *args, **kwargs)
    try:
        relationship = self.relationship
        if (_is_couple_bit(bit) and relationship is not None and not relationship.is_object_rel
                and not relationship.has_bit(relationship.sim_id_a, RelationshipGlobalTuning.STEADY_RELATIONSHIP_BIT)):
            _forget_partner(relationship.sim_id_a, relationship.sim_id_b)
            _forget_partner(relationship.sim_id_b, relationship.sim_id_a)
    except Exception:
        logger.exception('Could not clear the saved partner entry')
    return result


BidirectionalRelationshipData.remove_bit = _remove_bit


def _patch_relationship_deletion():
    """Also clear the saved entry when a player's Sim has a whole relationship deleted."""
    from relationships.relationship_service import RelationshipService
    from sims.sim_info_lod import SimInfoLODLevel

    original_destroy = RelationshipService.destroy_relationship
    original_destroy_all = RelationshipService.destroy_all_relationships
    destroy_all_depth = [0]

    def is_deliberate(service, sim_id_a, sim_id_b, notify_client):
        # The game deletes relationships by itself while loading, when it removes a Sim, and to
        # trim old ones between unplayed Sims. Those couples must keep their saved entries.
        if not notify_client or destroy_all_depth[0] or service.suppress_client_updates:
            return False
        if service._find_relationship(sim_id_a, sim_id_b) is None:
            return False
        manager = services.sim_info_manager()
        sims = (manager.get(sim_id_a), manager.get(sim_id_b))
        if any(sim_info is None or sim_info.lod == SimInfoLODLevel.MINIMUM for sim_info in sims):
            return False
        return any(sim_info.is_player_sim for sim_info in sims)

    @functools.wraps(original_destroy)
    def destroy_relationship(self, sim_id_a, sim_id_b, notify_client=True):
        deliberate = False
        try:
            deliberate = is_deliberate(self, sim_id_a, sim_id_b, notify_client)
        except Exception:
            logger.exception('Could not check a deleted relationship')
        result = original_destroy(self, sim_id_a, sim_id_b, notify_client=notify_client)
        if deliberate:
            try:
                _forget_partner(sim_id_a, sim_id_b)
                _forget_partner(sim_id_b, sim_id_a)
            except Exception:
                logger.exception('Could not clear the saved partner entry')
        return result

    @functools.wraps(original_destroy_all)
    def destroy_all_relationships(self, *args, **kwargs):
        destroy_all_depth[0] += 1
        try:
            return original_destroy_all(self, *args, **kwargs)
        finally:
            destroy_all_depth[0] -= 1

    RelationshipService.destroy_relationship = destroy_relationship
    RelationshipService.destroy_all_relationships = destroy_all_relationships


try:
    _patch_relationship_deletion()
except Exception:
    # The main fix above still works without this part.
    logger.exception('Could not patch relationship deletion')


def _name(sim_id):
    sim_info = services.sim_info_manager().get(sim_id)
    return '{} {}'.format(sim_info.first_name, sim_info.last_name) if sim_info is not None else str(sim_id)


def _partner_state(sim_info, other_id):
    """'partner', 'promised' or 'stale' for one entry in a Sim's saved partner list."""
    tracker = sim_info.relationship_tracker
    steady = RelationshipGlobalTuning.STEADY_RELATIONSHIP_BIT
    engaged = RelationshipGlobalTuning.ENGAGEMENT_RELATIONSHIP_BIT
    if tracker.has_bit(other_id, steady):
        return 'partner'
    # EA also saves promised teens in this list, so they are not stale.
    for bit in RelationshipGlobalTuning.SIGNIFICANT_OTHER_RELATIONSHIP_BITS:
        if bit is not None and bit is not steady and bit is not engaged and tracker.has_bit(other_id, bit):
            return 'promised'
    return 'stale'


@sims4.commands.Command('mercab3.partners', command_type=sims4.commands.CommandType.Live)
def _show_partners(_connection=None):
    """Compare the active Sim's saved spouse, fiance and partners with their real relationship bits."""
    output = sims4.commands.CheatOutput(_connection)
    sim_info = services.active_sim_info()
    if sim_info is None:
        output('No active Sim.')
        return False
    tracker = sim_info.relationship_tracker
    spouse_id = sim_info.spouse_sim_id
    fiance_id = sim_info.fiance_sim_id
    partner_ids = list(sim_info.steady_sim_ids)
    output('{}: {} spouse, {} fiance, {} partner(s) saved  [Partner Fix {}]'.format(
        _name(sim_info.id), 1 if spouse_id else 0, 1 if fiance_id else 0, len(partner_ids), VERSION))
    if spouse_id:
        married = tracker.has_bit(spouse_id, RelationshipGlobalTuning.MARRIAGE_RELATIONSHIP_BIT)
        output('  {}: {}'.format(_name(spouse_id), 'spouse' if married else 'STALE spouse entry - not actually married'))
    if fiance_id:
        engaged = tracker.has_bit(fiance_id, RelationshipGlobalTuning.ENGAGEMENT_RELATIONSHIP_BIT)
        output('  {}: {}'.format(_name(fiance_id), 'fiance' if engaged else 'STALE fiance entry - not actually engaged'))
    for partner_id in partner_ids:
        state = _partner_state(sim_info, partner_id)
        output('  {}: {}'.format(_name(partner_id), 'STALE - saved as a partner, but is not one' if state == 'stale' else state))
    return True


@sims4.commands.Command('mercab3.partners_cleanup', command_type=sims4.commands.CommandType.Live)
def _clean_partners(confirm: bool = False, _connection=None):
    """List stale partner entries for every Sim in the save. Removes them only with 'true'."""
    output = sims4.commands.CheatOutput(_connection)
    manager = services.sim_info_manager()
    stale = [(sim_info, other_id)
             for sim_info in tuple(manager.values())
             for other_id in tuple(sim_info.steady_sim_ids)
             if manager.get(other_id) is not None and _partner_state(sim_info, other_id) == 'stale']
    if not stale:
        output('No stale partner entries found.')
        return True
    for sim_info, other_id in stale:
        output('  {} -> {}'.format(_name(sim_info.id), _name(other_id)))
    if not confirm:
        output('{} stale entries found. Nothing changed. To remove them: mercab3.partners_cleanup true'.format(len(stale)))
        return True
    for sim_info, other_id in stale:
        _forget_partner(sim_info.id, other_id)
    output('Removed {} stale entries. Save the game to keep the change.'.format(len(stale)))
    return True
